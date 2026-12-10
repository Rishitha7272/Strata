import re
from functools import lru_cache
from pathlib import Path

from executor import Decision
from features import to_vector

MODEL_PATH = Path(__file__).parent / "learn" / "policy.joblib"
THRESHOLD = 0.5
NOOP_MIN_SIM = 0.85   # a duplicate must be almost the same text

ADD_CUE = re.compile(r"\b(another|also|too|second|as well|other|more)\b", re.I)
REPLACE_CUE = re.compile(r"\b(moved|switched|now|sold|quit|stopped|gave up|no longer|left|"
                         r"ported|relocated|started|joined|changed|renamed|drifted)\b", re.I)
NEGATION = re.compile(r"\b(not|no longer|never|stopped|quit|gave up|isn't|doesn't|don't)\b", re.I)
CUE_ORDER = ["add_cue", "replace_cue", "new_negation"]


def cue_vector(said: str, new_text: str) -> list[float]:
    return [float(bool(ADD_CUE.search(said))),
            float(bool(REPLACE_CUE.search(said))),
            float(bool(NEGATION.search(new_text)))]


@lru_cache(maxsize=1)
def _model():
    import joblib
    return joblib.load(MODEL_PATH)


def decide(fact, candidates: list[dict], features: list[dict]) -> Decision:
    if not candidates:
        return Decision("RETAIN", reason="no related memories", policy="learned")

    model = _model()["model"]
    said = fact.source if fact.source and len(fact.source) <= 1000 else fact.text
    X = [to_vector(f) + cue_vector(said, fact.text) for f in features]
    probs = model.predict_proba(X)

    best = None
    for cand, f, p in zip(candidates, features, probs):
        for cls, pr in zip(model.classes_, p):
            if cls == "NONE" or pr < THRESHOLD:
                continue
            if cls == "NOOP" and f["similarity"] < NOOP_MIN_SIM:
                continue
            if best is None or pr > best[0]:
                best = (pr, cls, cand)

    if not best:
        return Decision("RETAIN", reason="learned: no action above threshold", policy="learned")
    pr, action, cand = best
    return Decision(action, target_id=cand["id"],
                    reason=f"learned {action} (p={pr:.2f})", policy="learned")