import importlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from build_dev import gold_state  # noqa: E402

OUT = HERE / "data" / "test.jsonl"


def build():
    out = []
    for path in sorted((HERE / "test_src").glob("*.py")):
        mod = importlib.import_module(f"test_src.{path.stem}")
        for i, c in enumerate(mod.CASES, 1):
            cid = f"test-{mod.PREFIX}-{i:03d}"
            n, sessions = 0, []
            for day, text, facts in c["sessions"]:
                fs = []
                for f in facts:
                    n += 1
                    fs.append({"fid": f"f{n}", **f})
                sessions.append({"day": day, "text": text, "facts": fs})

            fids = {f["fid"] for s in sessions for f in s["facts"]}
            for s in sessions:
                for f in s["facts"]:
                    assert f.get("target") is None or f["target"] in fids, f"{cid}: bad target"
            last = sessions[-1]["day"]
            assert c["probes"], f"{cid}: no probes"
            assert all(p["day"] >= last for p in c["probes"]), f"{cid}: probe before last session"

            final = max(p["day"] for p in c["probes"])
            out.append({"id": cid, "category": mod.CATEGORY, "sessions": sessions,
                        "gold_state": gold_state(sessions, final), "probes": c["probes"]})
    return out


if __name__ == "__main__":
    cases = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as fh:
        for c in cases:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"Saved {len(cases)} cases → {OUT}")
    print("categories:", dict(Counter(c["category"] for c in cases)))
    print("gold actions:", dict(Counter(f["gold_action"] for c in cases
                                        for s in c["sessions"] for f in s["facts"])))
    print("probe types:", dict(Counter(p["type"] for c in cases for p in c["probes"])))