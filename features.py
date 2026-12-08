from datetime import datetime

from store import parse

TYPES = ["stable", "preference", "temporary", "event"]

# fixed order for the learned policy (Step 12)
NUMERIC = [
    "similarity", "contradiction", "entailment", "neutral",
    "same_subject", "replaces_previous",
    "age_days", "access_count", "days_since_access",
    "old_confidence", "new_confidence", "subject_fragments",
]
FEATURE_ORDER = NUMERIC + [f"old_is_{t}" for t in TYPES] + [f"new_is_{t}" for t in TYPES]


def build(fact, cand: dict, store, now: datetime) -> dict:
    created = parse(cand["created_at"])
    last = parse(cand["last_accessed"]) or created
    return {
        # pair
        "similarity": cand["similarity"],
        "contradiction": cand["contradiction"],
        "entailment": cand["entailment"],
        "neutral": cand["neutral"],
        "same_subject": int(cand["same_subject"]),
        "replaces_previous": int(fact.replaces_previous),
        # old memory
        "age_days": (now - created).days,
        "access_count": cand["access_count"],
        "days_since_access": (now - last).days,
        "old_type": cand["type"],
        "old_confidence": cand["confidence"],
        # new fact
        "new_type": fact.type,
        "new_confidence": fact.confidence,
        # subject
        "subject_fragments": len(store.by_subject(fact.subject)),
    }


def build_all(fact, candidates: list[dict], store, now: datetime) -> list[dict]:
    return [build(fact, c, store, now) for c in candidates]


def to_vector(f: dict) -> list[float]:
    v = [float(f[k]) for k in NUMERIC]
    v += [1.0 if f["old_type"] == t else 0.0 for t in TYPES]
    v += [1.0 if f["new_type"] == t else 0.0 for t in TYPES]
    return v


# ---------- smoke test ----------
if __name__ == "__main__":
    from datetime import timedelta

    from contradiction import find_candidates
    from extractor import Fact
    from store import Store
    from vector_index import VectorIndex

    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)

    s, v = Store(":memory:"), VectorIndex(ephemeral=True)
    ids = {}
    for text, subj, typ in [("User lives in Chennai", "residence", "stable"),
                            ("User loves coffee", "drink", "preference"),
                            ("User has a dog named Buddy", "pets", "stable")]:
        ids[subj] = s.insert(text, subj, typ, 0.95, now=day(0))
        v.add(ids[subj], text, subj)

    # Chennai recalled 12 times, last on Day 237
    s.bump_access([ids["residence"]] * 12, now=day(237))

    new_facts = [
        Fact(text="User lives in Bangalore", subject="residence", type="stable",
             confidence=0.95, replaces_previous=True),
        Fact(text="User has a dog named Scout", subject="pets", type="stable",
             confidence=0.95, replaces_previous=False),
    ]

    now = day(240)
    for f in new_facts:
        for c in find_candidates(f, s, v):
            feats = build(f, c, s, now)
            print(f"\n{f.text}  vs  {c['text']}")
            print(feats)
            print("vector:", to_vector(feats))
            assert len(to_vector(feats)) == len(FEATURE_ORDER)

    bang = build(new_facts[0], find_candidates(new_facts[0], s, v)[0], s, now)
    assert bang["age_days"] == 240
    assert bang["access_count"] == 12
    assert bang["days_since_access"] == 3
    assert bang["replaces_previous"] == 1 and bang["same_subject"] == 1

    print("\nStep 5 OK")