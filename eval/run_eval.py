import argparse
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from answerer import answer            # noqa: E402
from baseline_naive import NaiveMemory  # noqa: E402
from llm import chat_json               # noqa: E402
from memory import Recall               # noqa: E402

BASE = datetime(2026, 1, 1)
day = lambda n: BASE + timedelta(days=n)
HERE = Path(__file__).parent
RESULTS = HERE / "results"
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "openai/gpt-oss-20b")

def _mem0():
    from baseline_mem0 import Mem0Memory
    return Mem0Memory()

SYSTEMS = {
    "naive": lambda: NaiveMemory(),
    "rules": lambda: Recall(policy="rules", ephemeral=True),
    "llm":   lambda: Recall(policy="llm", ephemeral=True),
    "learned": lambda: Recall(policy="learned", ephemeral=True),
    "mem0":  lambda: _mem0(),
}

JUDGE = """You grade an answer produced by a memory-backed assistant.
Return JSON: {"verdict": "CORRECT" | "STALE" | "WRONG"}

CORRECT: the answer matches the gold answer in meaning. Extra harmless detail is fine
         (e.g. also mentioning a past value, clearly marked as past).
STALE:   the answer presents the stale value as current, INCLUDING saying both the stale
         and the gold value are current (e.g. "learning both Spanish and Japanese"
         when Spanish is the stale value).
WRONG:   anything else, including "I don't know" when the gold answer has a value.
If the gold answer says there is no current information, then "I don't know",
"No" or "no longer" all count as CORRECT."""


def judge(question, gold, stale, ans) -> str:
    msg = (f"Question: {question}\nGold answer: {gold}\n"
           f"Stale answer: {stale or '(none)'}\nAnswer to grade: {ans}")
    try:
        r = chat_json([{"role": "system", "content": JUDGE},
                       {"role": "user", "content": msg}], model=JUDGE_MODEL)
        v = str(r.get("verdict", "WRONG")).upper()
        return v if v in {"CORRECT", "STALE", "WRONG"} else "WRONG"
    except Exception:
        return "WRONG"


def timed(fn, *a, **kw):
    t = time.perf_counter()
    out = fn(*a, **kw)
    return out, (time.perf_counter() - t) * 1000


# ---------- own test set ----------
def run_case(make, case, k=5) -> dict:
    mem, rem_ms, actions = make(), [], []
    for s in case["sessions"]:
        out, ms = timed(mem.remember, s["text"], now=day(s["day"]))
        rem_ms.append(ms)
        actions += [f"D{s['day']} {x['action']}: {x['fact']}" for x in out]
        mem.maintain(now=day(s["day"]))
    now = day(case["ask_day"])
    mem.maintain(now=now)
    ctx, rec_ms = timed(mem.recall_text, case["question"], now=now, k=k)
    ans = answer(case["question"], ctx, now)
    return {
        "id": case["id"], "kind": case["kind"], "question": case["question"],
        "gold": case["gold"], "stale": case["stale"], "context": ctx, "answer": ans,
        "verdict": judge(case["question"], case["gold"], case["stale"], ans),
        "size": mem.size(), "remember_ms": mean(rem_ms), "recall_ms": rec_ms,
        "actions": actions,
    }


def summarize_stale(rows) -> dict:
    by = defaultdict(list)
    for r in rows:
        by[r["kind"]].append(r)
    acc = lambda rs: round(100 * mean(r["verdict"] == "CORRECT" for r in rs), 1) if rs else None
    return {
        "n": len(rows),
        "qa_acc": acc(rows),
        "current_acc": acc(by["current"]),
        "stale_err": round(100 * mean(r["verdict"] == "STALE" for r in by["current"]), 1)
                     if by["current"] else None,
        "temporal_acc": acc(by["before"]),
        "expired_acc": acc(by["expired"]),
        "merged_acc": acc(by["merged"]),
        "duplicate_acc": acc(by["duplicate"]),
        "mem_size": round(mean(r["size"] for r in rows), 2),
        "remember_ms": round(mean(r["remember_ms"] for r in rows)),
        "recall_ms": round(mean(r["recall_ms"] for r in rows)),
    }


# ---------- LoCoMo subset ----------
def run_locomo(make, n_convs, max_sessions, k=10) -> list[dict]:
    from load_locomo import load
    rows = []
    for conv in load(n_convs=n_convs, max_sessions=max_sessions):
        mem = make()
        for s in conv["sessions"]:
            mem.remember(s["text"], now=s["time"], speakers=conv["speakers"])
            mem.maintain(now=s["time"])
        now = conv["ask_time"]
        for q in conv["qa"]:
            try:
                ctx = mem.recall_text(q["question"], now=now, k=k)
                ans = answer(q["question"], ctx, now)
                v = judge(q["question"], q["answer"], None, ans)
            except Exception as e:
                ans, v = repr(e), "ERROR"
            rows.append({"conv": conv["sample_id"], "category": q["category"],
                         "question": q["question"], "gold": q["answer"], "answer": ans,
                         "verdict": v})
            print(f"    {v:7} {q['question'][:70]}")
    return rows

def summarize_locomo(rows) -> dict:
    by = defaultdict(list)
    for r in rows:
        by[r["category"]].append(r["verdict"] == "CORRECT")
    out = {"n": len(rows), "qa_acc": round(100 * mean(r["verdict"] == "CORRECT" for r in rows), 1)}
    out.update({c: round(100 * mean(v), 1) for c, v in sorted(by.items())})
    return out


# ---------- output ----------
def save(system, key, rows, summary):
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / f"{system}_{key}.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    path = RESULTS / f"{system}.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data[key] = summary
    path.write_text(json.dumps(data, indent=2))


def table() -> str:
    cols = [("qa_acc", "QA acc %"), ("current_acc", "Current %"), ("stale_err", "Stale err % ↓"), ("temporal_acc", "Temporal %"),
            ("expired_acc", "Expired %"), ("merged_acc", "Merged %"), ("duplicate_acc", "Dup %"),
            ("mem_size", "Mem size"), ("remember_ms", "Remember ms"), ("recall_ms", "Recall ms")]
    lines = ["| System | " + " | ".join(c[1] for c in cols) + " | LoCoMo QA % |",
             "|---" * (len(cols) + 2) + "|"]
    for name in SYSTEMS:
        p = RESULTS / f"{name}.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text())
        s, lo = d.get("stale", {}), d.get("locomo", {})
        vals = [str(s.get(k, "–")) for k, _ in cols]
        lines.append(f"| {name} | " + " | ".join(vals) + f" | {lo.get('qa_acc', '–')} |")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", nargs="+", default=["naive", "rules"], choices=list(SYSTEMS))
    ap.add_argument("--limit", type=int, default=None, help="only the first N cases")
    ap.add_argument("--locomo", action="store_true", help="also run the LoCoMo subset")
    ap.add_argument("--convs", type=int, default=1)
    ap.add_argument("--sessions", type=int, default=5)
    ap.add_argument("--ids", type=int, nargs="+", default=None, help="only these case ids")
    args = ap.parse_args()

    cases = [json.loads(l) for l in open(HERE / "recall_stale.jsonl")]
    if args.ids:
        cases = [c for c in cases if c["id"] in args.ids]
    cases = cases[:args.limit]

    for name in args.systems:
        print(f"\n=== {name}: {len(cases)} cases ===")
        rows = []
        for c in cases:
            try:
                r = run_case(SYSTEMS[name], c)
            except Exception as e:
                r = {"id": c["id"], "kind": c["kind"], "verdict": "ERROR", "error": repr(e),
                     "size": 0, "remember_ms": 0, "recall_ms": 0}
            rows.append(r)
            print(f"  #{c['id']:<3} {c['kind']:9} {r['verdict']:7} {r.get('answer', r.get('error', ''))[:70]}")
        save(name, "stale", rows, summarize_stale(rows))

        if args.locomo:
            print(f"\n--- {name}: LoCoMo ---")
            lrows = run_locomo(SYSTEMS[name], args.convs, args.sessions)
            save(name, "locomo", lrows, summarize_locomo(lrows))

    md = table()
    (RESULTS / "results.md").write_text(md + "\n")
    print("\n" + md)