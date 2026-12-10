import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

from memory import Recall  # noqa: E402
from run_eval import RESULTS, run_case, summarize_stale  # noqa: E402

ABLATIONS = {
    "full (rules)":                 set(),
    "− archive (keep both)":        {"archive"},
    "− archive (delete old)":       {"delete_old"},
    "− update / merge":             {"update"},
    "− duplicate check":            {"noop"},
    "− expiry":                     {"expire"},
    "− consolidation":              {"consolidate"},
    "− temporal recall":            {"temporal_recall"},
    "− LLM tie-break":              {"tiebreak"},
}
COLS = [("qa_acc", "QA %"), ("current_acc", "Current %"), ("stale_err", "Stale err %"),
        ("temporal_acc", "Temporal %"), ("expired_acc", "Expired %"), ("merged_acc", "Merged %"),
        ("duplicate_acc", "Dup %"), ("mem_size", "Mem size")]


def table(summaries: dict) -> str:
    full = summaries.get("full (rules)", {}).get("qa_acc")
    lines = ["| Ablation | " + " | ".join(h for _, h in COLS) + " | Δ QA |",
             "|---" * (len(COLS) + 2) + "|"]
    for name in ABLATIONS:
        if name not in summaries:
            continue
        s = summaries[name]
        vals = [str(s.get(k, "–")) for k, _ in COLS]
        delta = "—" if name.startswith("full") or full is None else f"{s['qa_acc'] - full:+.1f}"
        lines.append(f"| {name} | " + " | ".join(vals) + f" | {delta} |")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", type=int, nargs="+", default=None)
    args = ap.parse_args()

    cases = [json.loads(l) for l in open(HERE / "recall_stale.jsonl")]
    if args.ids:
        cases = [c for c in cases if c["id"] in args.ids]

    RESULTS.mkdir(exist_ok=True)
    done_path = RESULTS / "ablations.json"
    summaries = json.loads(done_path.read_text()) if done_path.exists() else {}

    for name, off in ABLATIONS.items():
        if name in summaries:
            print(f"\n=== {name} === (already done, skipping)")
            continue
        print(f"\n=== {name} ===")
        rows = []
        for c in cases:
            try:
                r = run_case(lambda: Recall("rules", ephemeral=True, ablate=off), c)
            except Exception as e:
                r = {"id": c["id"], "kind": c["kind"], "verdict": "ERROR", "error": repr(e),
                     "size": 0, "remember_ms": 0, "recall_ms": 0}
            rows.append(r)
            print(f"  #{c['id']:<3} {c['kind']:9} {r['verdict']}")
        if any(r["verdict"] == "ERROR" for r in rows):
            print(f"  ⚠ errors in '{name}' (probably rate limit), not saved; rerun later")
            continue
        summaries[name] = summarize_stale(rows)
        done_path.write_text(json.dumps(summaries, indent=2))

    md = table(summaries)
    (RESULTS / "ablations.md").write_text(md + "\n")
    print("\n" + md)