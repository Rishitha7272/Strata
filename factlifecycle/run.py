import argparse
import json
import sys
import time
from pathlib import Path
from statistics import mean

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(HERE)]

import llm  # noqa: E402
# pyrefly: ignore[missing-import]
from adapters import ADAPTERS, at  # noqa: E402
from answerer import answer  # noqa: E402
# pyrefly: ignore[missing-import]
from run_eval import judge  # noqa: E402


def snap():
    return dict(llm.USAGE)


def diff(a, b):
    return {k: b[k] - a[k] for k in a}


def run_case(ad, case, track, with_probes):
    ad.reset()
    u0 = snap()
    ingest_ms, decisions = [], []
    for s in case["sessions"]:
        t = time.perf_counter()
        if track == "policy":
            decisions += ad.ingest_facts(s["facts"], s["text"], s["day"])
        else:
            ad.ingest(s["text"], s["day"])
        ingest_ms.append((time.perf_counter() - t) * 1000)
        ad.maintain(s["day"])
    u_mem = diff(u0, snap())

    probes, query_ms = [], []
    for p in sorted(case["probes"], key=lambda p: p["day"]):
        ad.maintain(p["day"])
        t = time.perf_counter()
        ctx = ad.answer_context(p["question"], p["day"])
        query_ms.append((time.perf_counter() - t) * 1000)
        row = {**p, "context": ctx}
        if with_probes:
            ans = answer(p["question"], ctx, at(p["day"]))
            row["answer"] = ans
            row["verdict"] = judge(p["question"], p["gold"], ", ".join(p["stale"]) or None, ans)
        probes.append(row)

    ad.maintain(max(p["day"] for p in case["probes"]))
    return {"id": case["id"], "category": case["category"], "decisions": decisions,
            "state": ad.state(), "probes": probes,
            "ingest_ms": mean(ingest_ms), "query_ms": mean(query_ms), "memory_usage": u_mem}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True, choices=list(ADAPTERS))
    ap.add_argument("--track", default="policy", choices=["policy", "e2e"])
    ap.add_argument("--split", default="test", choices=["dev", "test"])
    ap.add_argument("--categories", nargs="+", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-probes", action="store_true", help="skip answering/judging (state metrics only)")
    ap.add_argument("--run", type=int, default=1, help="repeat index (use a different LLM_CACHE per run)")
    args = ap.parse_args()

    cases = [json.loads(l) for l in open(HERE / "data" / f"{args.split}.jsonl")]
    if args.categories:
        cases = [c for c in cases if c["category"] in args.categories]
    cases = cases[:args.limit]

    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"{args.system}_{args.track}_{args.split}_r{args.run}.jsonl"
    done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()

    ad = ADAPTERS[args.system]()
    todo = [c for c in cases if c["id"] not in done]
    print(f"{args.system} · {args.track} · {args.split} · run {args.run}: "
          f"{len(todo)} to run, {len(done)} already done")

    for i, c in enumerate(todo, 1):
        try:
            row = run_case(ad, c, args.track, not args.no_probes)
        except Exception as e:
            print(f"  [{i}/{len(todo)}] {c['id']} ERROR {e!r}  (not saved; rerun to retry)")
            continue
        with open(out, "a") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        verdicts = " ".join(p.get("verdict", "-") for p in row["probes"])
        print(f"  [{i}/{len(todo)}] {c['id']:<14} {verdicts}")
    print(f"Saved → {out}")