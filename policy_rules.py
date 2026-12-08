from executor import Decision

DUP_SIM, DUP_ENT = 0.92, 0.7          # rule 1
CONTRA = 0.8                          # rule 2 / 3
CROSS_SIM, CROSS_CONTRA = 0.8, 0.9    # rule 2 across different subjects
UPDATE_SIM = 0.7                      # rule 3: same thing, compatible extra info


def decide(fact, candidates: list[dict], features: list[dict]) -> Decision:
    pairs = sorted(zip(candidates, features), key=lambda p: -p[1]["similarity"])

    # Guard: a temporary fact never touches a non-temporary memory
    pairs = [(c, f) for c, f in pairs
             if not (f["new_type"] == "temporary" and f["old_type"] != "temporary")]

    # 1. duplicate
    for c, f in pairs:
        if f["similarity"] >= DUP_SIM and f["entailment"] >= DUP_ENT:
            return Decision("NOOP", target_id=c["id"],
                            reason=f"duplicate (sim {f['similarity']:.2f}, entail {f['entailment']:.2f})")

    # 2. conflict + replaces → archive old, retain new
    for c, f in pairs:
        conflict = f["contradiction"] >= CONTRA and (
            f["same_subject"] or
            (f["similarity"] >= CROSS_SIM and f["contradiction"] >= CROSS_CONTRA))
        if conflict and f["replaces_previous"]:
            return Decision("ARCHIVE", target_id=c["id"],
                            reason=f"contradiction {f['contradiction']:.2f} with new {fact.subject} fact")

    # 3. same subject, adds info → merge
    for c, f in pairs:
        if f["same_subject"] and (f["contradiction"] >= CONTRA or f["similarity"] >= UPDATE_SIM):
            return Decision("UPDATE", target_id=c["id"],
                            reason=f"adds to existing {fact.subject} fact (sim {f['similarity']:.2f})")

    # 4. new
    return Decision("RETAIN", reason="no matching memory")