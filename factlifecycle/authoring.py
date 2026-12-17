def F(text, subject, action="ADD", target=None, type="stable", offset=0, until=None, alt=None):
    f = {"text": text, "subject": subject, "type": type, "gold_action": action}
    if target:
        f["target"] = target
    if offset:
        f["offset_days"] = offset
    if until is not None:
        f["until_day"] = until
    if alt:
        f["alt_actions"] = alt
    return f


def P(day, type, question, gold, stale=()):
    return {"day": day, "type": type, "question": question, "gold": gold, "stale": list(stale)}


def C(sessions, probes, note=""):
    """sessions: [(day, text, [F, ...]), ...]; fact ids f1, f2, ... follow this order."""
    return {"sessions": sessions, "probes": probes, "note": note}


NEVER = "No, that was a mistake; it was never true"