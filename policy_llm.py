import json

from executor import Decision
from llm import chat_json

SYSTEM = """You manage a long-term memory about a person. A NEW fact has arrived.
Decide what to do with it, given the most related EXISTING memories and their scores.

Actions:
- RETAIN:  store the new fact as a new memory (nothing related, or both should stay separate)
- NOOP:    the new fact is already stored with the same meaning -> target_id = that memory
- UPDATE:  both are true and belong together -> merge into the target; give merged_text
           (one fact, same style as the memories, keeping every detail from both)
- ARCHIVE: the new fact makes the target memory no longer true -> the target is archived
           and the new fact is stored

Guidance:
- Use what the user said as the main evidence for "replace" vs "add".
- A temporary fact (busy this week, travelling) must never archive or update a stable fact.
- NLI contradiction is only a hint: "dog Buddy" vs "dog Scout" scores high but can be an addition.

Return JSON: {"action": "...", "target_id": "<id or null>", "merged_text": "<text or null>",
              "reason": "<short reason>"}"""

ACTIONS = {"RETAIN", "NOOP", "UPDATE", "ARCHIVE"}


def decide(fact, candidates: list[dict], features: list[dict]) -> Decision:
    if not candidates:
        return Decision("RETAIN", reason="no related memories", policy="llm")

    mems = [json.dumps({
        "id": c["id"], "text": c["text"], "subject": c["subject"], "type": c["type"],
        "age_days": f["age_days"], "access_count": f["access_count"],
        "similarity": round(f["similarity"], 2),
        "contradiction": round(f["contradiction"], 2),
        "entailment": round(f["entailment"], 2),
    }) for c, f in zip(candidates, features)]

    said = fact.source if len(fact.source) <= 1000 else ""
    user = (f"NEW fact: {fact.text}\n"
            f"subject: {fact.subject} | type: {fact.type} | "
            f"extractor_says_replaces: {fact.replaces_previous}\n"
            f"What the user said: \"{said}\"\n\n"
            f"EXISTING memories:\n" + "\n".join(mems))

    try:
        r = chat_json([{"role": "system", "content": SYSTEM},
                       {"role": "user", "content": user}],
                      max_tokens=800, reasoning_effort="medium")
    except json.JSONDecodeError:
        return Decision("RETAIN", reason="invalid LLM output", policy="llm")

    action = str(r.get("action", "RETAIN")).upper()
    tid = r.get("target_id")
    if action not in ACTIONS:
        action = "RETAIN"
    if action != "RETAIN" and tid not in {c["id"] for c in candidates}:
        return Decision("RETAIN", reason=f"invalid target for {action}", policy="llm")

    return Decision(
        action,
        target_id=tid if action != "RETAIN" else None,
        merged_text=(r.get("merged_text") or None) if action == "UPDATE" else None,
        reason=str(r.get("reason", ""))[:200],
        policy="llm",
    )