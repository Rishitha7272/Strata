import json
import re
from datetime import datetime, timedelta
from pathlib import Path

PATH = Path(__file__).parent / "locomo10.json"
CATEGORIES = {1: "multi_hop", 2: "temporal", 3: "open_domain", 4: "single_hop", 5: "adversarial"}


def parse_time(s: str) -> datetime:
    for fmt in ("%I:%M %p on %d %B, %Y", "%I:%M %p on %d %b, %Y"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except ValueError:
            pass
    raise ValueError(f"Unknown date format: {s}")


def turn_text(t: dict) -> str:
    s = f"{t['speaker']}: {t['text']}"
    if t.get("blip_caption"):
        s += f" [shares a photo of {t['blip_caption']}]"
    return s


def load(n_convs: int = 1, max_sessions: int = 5, categories=(1, 2, 4), path=PATH) -> list[dict]:
    """Small subset: first n_convs conversations, first max_sessions sessions each,
    only questions whose evidence lies inside those sessions. Adversarial (5) skipped."""
    data = json.load(open(path))
    out = []
    for sample in data[:n_convs]:
        conv = sample["conversation"]
        nums = sorted(int(m.group(1)) for k in conv
                      if (m := re.fullmatch(r"session_(\d+)", k)) and conv[k])[:max_sessions]

        sessions = [{
            "n": n,
            "time": parse_time(conv[f"session_{n}_date_time"]),
            "text": "\n".join(turn_text(t) for t in conv[f"session_{n}"]),
        } for n in nums]

        allowed, qa = set(nums), []
        for q in sample["qa"]:
            if q.get("category") not in categories or "answer" not in q:
                continue
            ev = {int(x) for e in q.get("evidence", []) for x in re.findall(r"D(\d+):", e)}
            if ev and ev <= allowed:
                qa.append({"question": q["question"], "answer": str(q["answer"]),
                           "category": CATEGORIES[q["category"]]})

        out.append({
            "sample_id": sample["sample_id"],
            "speakers": [conv["speaker_a"], conv["speaker_b"]],
            "sessions": sessions,
            "ask_time": sessions[-1]["time"] + timedelta(days=1),
            "qa": qa,
        })
    return out


if __name__ == "__main__":
    import sys
    from collections import Counter
    sys.path.insert(0, str(Path(__file__).parent.parent))

    convs = load(n_convs=1, max_sessions=5)
    for c in convs:
        print(f"{c['sample_id']}: {' & '.join(c['speakers'])}")
        print(f"  sessions: {len(c['sessions'])}  "
              f"({c['sessions'][0]['time']:%d %b %Y} → {c['sessions'][-1]['time']:%d %b %Y})")
        print(f"  turns in session 1: {c['sessions'][0]['text'].count(chr(10)) + 1}")
        print(f"  questions: {len(c['qa'])}  {dict(Counter(q['category'] for q in c['qa']))}")
        for q in c["qa"][:3]:
            print(f"    Q: {q['question']}  →  {q['answer']}")

    # one LLM call: extract facts from session 1
    from extractor import extract
    c = convs[0]
    facts = extract(c["sessions"][0]["text"], [], c["sessions"][0]["time"], c["speakers"])
    print(f"\nFacts from session 1 ({len(facts)}):")
    for f in facts[:10]:
        print(f"  [{f.type:10}] {f.subject:22} {f.text}")

    assert convs[0]["qa"], "no questions loaded"
    print("\nStep 9b OK")