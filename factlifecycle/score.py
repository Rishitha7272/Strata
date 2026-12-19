import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

from sklearn.metrics import f1_score  # noqa: E402

from contradiction import nli_probs  # noqa: E402
from llm import chat_json  # noqa: E402

PRICE_IN, PRICE_OUT = 0.15, 0.75      # $ per million tokens (Groq gpt-oss-120b list price when written)
TARGETED = {"SUPERSEDE", "MERGE", "NOOP", "CORRECT", "DISPUTE"}
NOT_CURRENT = {"historical", "expired", "corrected", "tentative", "disputed"}
MATCH_SYS = 'Does the MEMORY state, or clearly imply, the FACT? Return JSON {"yes": true or false}.'


def tok(s: str) -> int:
    return int(len(s.split()) * 1.3)


def llm_entails(m: str, g: str) -> bool:
    try:
        r = chat_json([{"role": "system", "content": MATCH_SYS},
                       {"role": "user", "content": f"MEMORY: {m}\nFACT: {g}"}], max_tokens=200)
        return bool(r.get("yes"))
    except Exception:
        return False


def held_status(g_text, items, use_llm):
    """Status of the best-matching memory item for this gold fact, or None."""
    items = [it for it in items if it["status"] != "merged"]   # replaced by their consolidated fact
    if not items:
        return None
    best_e, best_status = 0.0, None
    for it, p in zip(items, nli_probs([(it["text"], g_text) for it in items])):
        e = p["entailment"]
        ok = e >= 0.7 or (use_llm and e >= 0.4 and llm_entails(it["text"], g_text))
        if ok and e > best_e:
            best_e, best_status = e, it["status"]
    return best_status


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def score(gold_cases, rows, use_llm):
    gold = {c["id"]: c for c in gold_cases}
    A = defaultdict(lambda: defaultdict(float))
    y_true, y_pred = [], []

    for r in rows:
        c = gold[r["id"]]
        for key in (c["category"], "ALL"):
            a = A[key]
            a["cases"] += 1

        facts = {f["fid"]: f for s in c["sessions"] for f in s["facts"]}
        status = {g["fid"]: g["status"] for g in c["gold_state"]}

        # --- update classification (policy track only) ---
        pred = {d["fid"]: d for d in r["decisions"]}
        for fid, f in facts.items():
            if fid not in pred:
                continue
            d = pred[fid]
            ok_actions = {f["gold_action"], *f.get("alt_actions", [])}
            ok = d["action"] in ok_actions
            if ok and d["action"] == f["gold_action"] and d["action"] in TARGETED and f.get("target"):
                ok = d["target_fid"] == f["target"]
            y_true.append(f["gold_action"])
            y_pred.append(f["gold_action"] if ok else d["action"])
            for key in (c["category"], "ALL"):
                A[key]["cls_n"] += 1
                A[key]["cls_ok"] += ok

        # --- memory state ---
        for fid, gs in status.items():
            h = held_status(facts[fid]["text"], r["state"], use_llm)
            for key in (c["category"], "ALL"):
                a = A[key]
                if gs == "current":
                    a["gold_current"] += 1
                    a["false_arch"] += h != "current"
                if gs in ("current", "historical"):
                    a["keep"] += 1
                    a["lost"] += h is None
                if gs == "corrected":
                    a["corrected"] += 1
                    a["leaked"] += h is not None
                if gs in NOT_CURRENT:
                    a["not_current"] += 1
                    a["stale_state"] += h == "current"

        # --- probes ---
        for p in r["probes"]:
            v = p.get("verdict")
            for key in (c["category"], "ALL"):
                a = A[key]
                a["ctx_tokens"] += tok(p["context"])
                a["probes"] += 1
                if v is None:
                    continue
                if p["type"] == "current":
                    a["cur_n"] += 1
                    a["cur_ok"] += v == "CORRECT"
                    a["stale_ans"] += v == "STALE"
                else:
                    a["hist_n"] += 1
                    a["hist_ok"] += v == "CORRECT"

        # --- size, latency, cost ---
        active = [s for s in r["state"] if s["status"] == "current"]
        u = r["memory_usage"]
        for key in (c["category"], "ALL"):
            a = A[key]
            a["items"] += len(active)
            a["mem_tokens"] += sum(tok(s["text"]) for s in active)
            a["ingest_ms"] += r["ingest_ms"]
            a["llm_calls"] += u["calls"]
            a["in_tok"] += u["input_tokens"]
            a["out_tok"] += u["output_tokens"]

    out = {}
    for key, a in A.items():
        n = a["cases"]
        out[key] = {
            "cases": int(n),
            "cls_acc": pct(a["cls_ok"], a["cls_n"]),
            "current_acc": pct(a["cur_ok"], a["cur_n"]),
            "history_acc": pct(a["hist_ok"], a["hist_n"]),
            "stale_answer": pct(a["stale_ans"], a["cur_n"]),
            "false_archival": pct(a["false_arch"], a["gold_current"]),
            "info_loss": pct(a["lost"], a["keep"]),
            "correction_leak": pct(a["leaked"], a["corrected"]),
            "stale_state": pct(a["stale_state"], a["not_current"]),
            "mem_items": round(a["items"] / n, 2),
            "mem_tokens": round(a["mem_tokens"] / n, 1),
            "ctx_tokens": round(a["ctx_tokens"] / a["probes"], 1) if a["probes"] else None,
            "ingest_ms": round(a["ingest_ms"] / n),
            "llm_calls": round(a["llm_calls"] / n, 2),
            "cost_per_1k_cases_usd": round((a["in_tok"] * PRICE_IN + a["out_tok"] * PRICE_OUT)
                                           / 1e6 / n * 1000, 3),
        }
    if y_true:
        out["ALL"]["macro_f1"] = round(100 * f1_score(y_true, y_pred, average="macro", zero_division=0), 1)
    return out


COLS = [("cls_acc", "Cls acc"), ("current_acc", "Cur acc"), ("history_acc", "Hist acc"),
        ("stale_answer", "Stale ans ↓"), ("false_archival", "False arch ↓"), ("info_loss", "Info loss ↓"),
        ("correction_leak", "Corr leak ↓"), ("stale_state", "Stale state ↓"), ("mem_items", "Items")]


def table(summary):
    lines = ["| Category | " + " | ".join(h for _, h in COLS) + " |", "|---" * (len(COLS) + 1) + "|"]
    for key in sorted(k for k in summary if k != "ALL") + ["ALL"]:
        s = summary[key]
        lines.append(f"| {key} | " + " | ".join("–" if s.get(k) is None else str(s[k]) for k, _ in COLS) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True)
    ap.add_argument("--track", default="policy")
    ap.add_argument("--split", default="test")
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--no-llm-match", action="store_true", help="NLI-only matching (no LLM calls)")
    args = ap.parse_args()

    name = f"{args.system}_{args.track}_{args.split}_r{args.run}"
    rows = [json.loads(l) for l in open(HERE / "results" / f"{name}.jsonl")]
    gold_cases = [json.loads(l) for l in open(HERE / "data" / f"{args.split}.jsonl")]

    summary = score(gold_cases, rows, use_llm=not args.no_llm_match)
    (HERE / "results" / f"{name}_summary.json").write_text(json.dumps(summary, indent=2))
    a = summary["ALL"]
    print(table(summary))
    print(f"\nmacro-F1 {a.get('macro_f1', '–')} · items {a['mem_items']} · mem tokens {a['mem_tokens']} · "
          f"ctx tokens {a['ctx_tokens']} · ingest {a['ingest_ms']} ms · "
          f"LLM calls/case {a['llm_calls']} · ${a['cost_per_1k_cases_usd']} per 1k cases")