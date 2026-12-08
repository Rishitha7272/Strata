from functools import lru_cache

import numpy as np
from sentence_transformers import CrossEncoder

import config
from vector_index import embed

MIN_SIM = 0.6  # other-subject memories need at least this similarity to count as related


@lru_cache(maxsize=1)
def _nli() -> CrossEncoder:
    return CrossEncoder(config.NLI_MODEL)


@lru_cache(maxsize=1)
def _labels() -> dict[str, int]:
    """Read label order from the model instead of hard-coding it."""
    id2label = _nli().model.config.id2label
    return {v.lower(): int(k) for k, v in id2label.items()}


def nli_probs(pairs: list[tuple[str, str]]) -> list[dict]:
    """pairs = [(premise, hypothesis), ...] -> [{'contradiction','entailment','neutral'}, ...]"""
    if not pairs:
        return []
    probs = _nli().predict(pairs, apply_softmax=True, show_progress_bar=False)
    L = _labels()
    return [{k: float(p[i]) for k, i in L.items()} for p in probs]


def pair_scores(old: str, new: str) -> dict:
    return score_many(new, [old])[0]


def score_many(new: str, olds: list[str]) -> list[dict]:
    """NLI both directions. contradiction = max (either way conflicts),
    entailment = min (mutual = duplicate), neutral = the rest."""
    pairs = []
    for o in olds:
        pairs += [(o, new), (new, o)]
    p = nli_probs(pairs)
    out = []
    for i in range(len(olds)):
        a, b = p[2 * i], p[2 * i + 1]
        c = max(a["contradiction"], b["contradiction"])
        e = min(a["entailment"], b["entailment"])
        out.append({
            "contradiction": round(c, 4),
            "entailment": round(e, 4),
            "neutral": round(max(0.0, 1 - c - e), 4),
        })
    return out


def entails(premise: str, hypothesis: str) -> float:
    """One-way entailment; used by the consolidation safety check."""
    return nli_probs([(premise, hypothesis)])[0]["entailment"]


def find_candidates(fact, store, index, k: int = 5) -> list[dict]:
    """Active memories related to a new fact: vector top-k + same subject.
    Returns memory rows + similarity, same_subject, contradiction, entailment, neutral."""
    ids = {h["id"] for h in index.search(fact.text, k=k)}
    ids |= {m["id"] for m in store.by_subject(fact.subject)}
    mems = [m for m in store.get_many(list(ids)) if m["status"] == "active"]
    if not mems:
        return []

    vecs = np.array(embed([fact.text] + [m["text"] for m in mems]))
    sims = vecs[1:] @ vecs[0]

    kept = []
    for m, s in zip(mems, sims):
        same = m["subject"] == fact.subject
        if same or s >= MIN_SIM:
            kept.append({**m, "similarity": round(float(s), 4), "same_subject": same})
    if not kept:
        return []

    for c, sc in zip(kept, score_many(fact.text, [c["text"] for c in kept])):
        c.update(sc)
    return sorted(kept, key=lambda x: -x["similarity"])


# ---------- smoke test ----------
if __name__ == "__main__":
    from datetime import datetime, timedelta

    from extractor import Fact
    from store import Store
    from vector_index import VectorIndex

    print("Label order:", _labels())

    tests = [
        ("User lives in Chennai", "User lives in Bangalore", "contradiction"),
        ("User loves coffee", "User does not drink coffee", "contradiction"),
        ("User has a dog named Buddy", "User has a dog named Scout", "not contradiction"),
        ("User lives in Chennai", "User resides in Chennai", "duplicate"),
        ("User lives in Bangalore", "User will be in Delhi for a conference", "not contradiction"),
    ]
    print(f"\n{'old':32} {'new':42} {'contra':>7} {'entail':>7} {'neutral':>7}")
    res = {}
    for old, new, expect in tests:
        s = pair_scores(old, new)
        res[(old, new)] = s
        print(f"{old:32} {new:42} {s['contradiction']:7.2f} {s['entailment']:7.2f} "
              f"{s['neutral']:7.2f}  ({expect})")

    assert res[tests[0][:2]]["contradiction"] > 0.9, "Chennai vs Bangalore should contradict"
    print("Buddy vs Scout contradiction:", res[tests[2][:2]]["contradiction"],
          "→ handled by replaces_previous in the policy, not NLI")

    # finder: Day 0 memories, then Day 240 facts
    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)
    s, v = Store(":memory:"), VectorIndex(ephemeral=True)
    for text, subj, typ in [("User lives in Chennai", "residence", "stable"),
                            ("User loves coffee", "drink", "preference"),
                            ("User has a dog named Buddy", "pets", "stable")]:
        mid = s.insert(text, subj, typ, 1.0, now=day(0))
        v.add(mid, text, subj)

    new_facts = [
        Fact(text="User lives in Bangalore", subject="residence", type="stable", confidence=1.0),
        Fact(text="User has a dog named Scout", subject="pets", type="stable", confidence=1.0),
        Fact(text="User is busy with exams this week", subject="schedule", type="temporary",
             confidence=1.0),
    ]
    print()
    for f in new_facts:
        cands = find_candidates(f, s, v)
        print(f"> {f.text}")
        for c in cands:
            print(f"   ↳ {c['text']:30} sim={c['similarity']:.2f} same={c['same_subject']} "
                  f"contra={c['contradiction']:.2f}")
        if not cands:
            print("   ↳ (no candidates → RETAIN)")

    bang = find_candidates(new_facts[0], s, v)
    assert bang and bang[0]["text"] == "User lives in Chennai" and bang[0]["same_subject"]
    assert find_candidates(new_facts[2], s, v) == []

    print("\nStep 4 OK")