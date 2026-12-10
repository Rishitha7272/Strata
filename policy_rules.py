import re
from functools import lru_cache

from executor import Decision
from llm import chat_json

DUP_SIM, DUP_ENT = 0.92, 0.7          # rule 1
CONTRA = 0.8                          # strong NLI conflict
CROSS_SIM, CROSS_CONTRA = 0.8, 0.9    # conflict across different subjects
UPDATE_SIM = 0.7                      # same subject, clearly about the same thing
REPLACE_SIM = 0.5                     # looser, when the extractor says "replaces"
NEGATION = re.compile(r"\b(not|no longer|never|stopped|quit|gave up|isn't|doesn't|don't)\b", re.I)

RELATION_SYSTEM = """You compare an OLD fact and a NEW fact about the same person.
Use what the user just said as the main evidence.
Return JSON: {"relation": "same" | "add" | "replace"}

same    = the new fact says the same thing (rewording, or a small typo)
add     = both are true at the same time
replace = the new fact makes the old fact false

Words like "another", "also", "too", "second one", "as well" mean add.
Words like "moved", "switched", "now", "sold", "gave away", "started third year" mean replace.

Examples:
OLD: User has a dog named Buddy | NEW: User has a dog named Scout | said: "Got another dog, Scout." -> add
OLD: User speaks Telugu | NEW: User speaks Tamil | said: "I'm fluent in Tamil too." -> add
OLD: User is in second year of B.Tech | NEW: User is in third year | said: "Just started my third year." -> replace
OLD: User uses a Dell XPS | NEW: User has a MacBook Air | said: "Got a MacBook Air and gave the Dell to my brother." -> replace
OLD: User works at Infosys | NEW: User works at Infosks | said: "Still working at Infosys." -> same"""


@lru_cache(maxsize=4096)
def relation(old: str, new: str, said: str = "") -> str:
    user = f"OLD: {old}\nNEW: {new}"
    if said:
        user += f"\nWhat the user just said: \"{said}\""
    r = chat_json([{"role": "system", "content": RELATION_SYSTEM},
                   {"role": "user", "content": user}],
                  max_tokens=600, reasoning_effort="medium")
    rel = str(r.get("relation", "add")).lower()
    return rel if rel in {"same", "add", "replace"} else "add"


def decide(fact, candidates: list[dict], features: list[dict], tiebreak: bool = True) -> Decision:
    pairs = sorted(zip(candidates, features), key=lambda p: -p[1]["similarity"])

    # Guard: a temporary fact never touches a non-temporary memory
    pairs = [(c, f) for c, f in pairs
             if not (f["new_type"] == "temporary" and f["old_type"] != "temporary")]

    # 1. duplicate
    for c, f in pairs:
        if f["similarity"] >= DUP_SIM and f["entailment"] >= DUP_ENT:
            return Decision("NOOP", target_id=c["id"],
                            reason=f"duplicate (sim {f['similarity']:.2f}, entail {f['entailment']:.2f})")

    # 2. strong evidence of replacement → archive without asking
    for c, f in pairs:
        negates = bool(NEGATION.search(fact.text)) and f["contradiction"] >= 0.9
        if not (fact.replaces_previous or negates):
            continue
        strong_same = f["same_subject"] and f["contradiction"] >= CONTRA
        cross = f["similarity"] >= CROSS_SIM and f["contradiction"] >= CROSS_CONTRA
        if strong_same or cross:
            return Decision("ARCHIVE", target_id=c["id"],
                            reason=f"replaced by new {fact.subject} fact "
                                   f"(contra {f['contradiction']:.2f})")

    # 3. same subject, related but ambiguous → ask how the two facts relate
    min_sim = REPLACE_SIM if fact.replaces_previous else UPDATE_SIM
    for c, f in pairs:
        if f["same_subject"] and (f["contradiction"] >= CONTRA or f["similarity"] >= min_sim):
            said = fact.source if len(fact.source) <= 1000 else ""
            rel = relation(c["text"], fact.text, said)
            if not tiebreak:
                return Decision("UPDATE", target_id=c["id"],
                                reason=f"adds to existing {fact.subject} fact (no tie-break)")
            if rel == "same":
                return Decision("NOOP", target_id=c["id"], reason="same fact (LLM check)")
            if rel == "replace":
                return Decision("ARCHIVE", target_id=c["id"],
                                reason=f"replaced (LLM check, sim {f['similarity']:.2f})")
            return Decision("UPDATE", target_id=c["id"],
                            reason=f"adds to existing {fact.subject} fact (LLM check)")

    # 4. new
    return Decision("RETAIN", reason="no matching memory")