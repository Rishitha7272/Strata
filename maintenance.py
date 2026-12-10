from collections import defaultdict
from datetime import datetime

import config
from contradiction import nli_probs
from executor import Decision, merge_texts
from store import parse

MIN_FRAGMENTS = 4        # consolidate a subject with at least this many active facts
MAX_FRAGMENTS = 8        # cap per merge so the merged text stays readable
MERGE_MIN_ENTAIL = 0.7   # merged text must entail every original
FORGET_MAX_CONF = 0.6


def run(store, executor, now: datetime, skip=frozenset()) -> list[dict]:
    out = []
    if "expire" not in skip:
        out += expire(store, executor, now)
    if "consolidate" not in skip:
        out += consolidate(store, executor, now)
    if "forget" not in skip:
        out += forget_stale(store, executor, now)
    return out


def expire(s, ex, now) -> list[dict]:
    out = []
    for m in s.expired(now):
        ex.apply(Decision("FORGET", target_id=m["id"],
                          reason=f"temporary fact expired on {m['expires_at'][:10]}"), now)
        out.append({"action": "FORGET", "text": m["text"], "why": "expired"})
    return out


def consolidate(s, ex, now) -> list[dict]:
    groups = defaultdict(list)
    for m in s.all("active"):
        if m["type"] != "temporary":
            groups[m["subject"]].append(m)

    out = []
    for subj, frags in groups.items():
        if len(frags) < MIN_FRAGMENTS:
            continue
        frags = sorted(frags, key=lambda m: m["valid_from"])[:MAX_FRAGMENTS]
        texts = [m["text"] for m in frags]
        merged = merge_texts(texts)

        # safety: merged text must still imply every original fact
        ent = [p["entailment"] for p in nli_probs([(merged, t) for t in texts])]
        if min(ent) < MERGE_MIN_ENTAIL:
            weakest = texts[ent.index(min(ent))]
            out.append({"action": "SKIP_CONSOLIDATE", "subject": subj, "merged": merged,
                        "why": f"lost '{weakest}' (entail {min(ent):.2f})"})
            continue

        ex.apply(Decision("CONSOLIDATE", target_ids=[m["id"] for m in frags], merged_text=merged,
                          reason=f"{len(frags)} fragments in '{subj}', min entail {min(ent):.2f}"),
                 now)
        out.append({"action": "CONSOLIDATE", "subject": subj, "text": merged,
                    "why": f"{len(frags)} fragments"})
    return out


def forget_stale(s, ex, now) -> list[dict]:
    out = []
    for m in s.all("active"):
        age = (now - parse(m["created_at"])).days
        if (m["type"] != "stable"                      # stable facts are never auto-forgotten
                and m["access_count"] == 0
                and age > config.FORGET_AFTER_DAYS
                and m["confidence"] < FORGET_MAX_CONF):
            ex.apply(Decision("FORGET", target_id=m["id"],
                              reason=f"unused for {age} days, confidence {m['confidence']:.2f}"), now)
            out.append({"action": "FORGET", "text": m["text"], "why": "stale"})
    return out


# ---------- smoke test ----------
if __name__ == "__main__":
    from datetime import timedelta

    from extractor import Fact
    from memory import Recall

    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)

    def F(text, subject, type, conf=0.95, exp=None):
        return Fact(text=text, subject=subject, type=type, confidence=conf, expires_in_days=exp)

    r = Recall(ephemeral=True)
    put = lambda f, n: r.ex.apply(Decision("RETAIN"), day(n), f)

    exam = put(F("User is busy with exams this week", "schedule", "temporary", exp=7), 240)
    for t in ["User likes dosa", "User likes biryani",
              "User dislikes mushrooms", "User loves filter coffee"]:
        put(F(t, "food", "preference"), 200)
    jazz = put(F("User might be into jazz", "music", "preference", conf=0.5), 100)
    tcs = put(F("User might work at TCS", "work", "stable", conf=0.5), 100)

    def show(n):
        rep = r.maintain(now=day(n))
        print(f"\nDay {n} maintenance:")
        for x in rep:
            print(f"  {x['action']:17} {x.get('text') or x.get('merged')}   ({x['why']})")
        if not rep:
            print("  (nothing)")

    show(246)
    assert r.s.get(exam) is not None, "exam fact should still exist on Day 246"

    show(248)
    assert r.s.get(exam) is None, "exam fact should be gone after Day 247"

    food = r.s.by_subject("food")
    print("\nActive food memories:", [m["text"] for m in food])
    assert len(food) == 1, "food fragments should be consolidated into one"

    assert r.s.get(jazz) is None, "low-confidence unused preference should be forgotten"
    assert r.s.get(tcs) is not None, "stable facts are never auto-forgotten"

    print("\nAudit trail:")
    for a in r.s.audit():
        print(f"  {a['time'][:10]} {a['action']:11} {a['reason']}")

    print("\nStep 8 OK")