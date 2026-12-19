import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent.parent
SRC = ROOT / "eval" / "recall_stale.jsonl"
OUT = Path(__file__).parent / "data" / "dev.jsonl"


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


def sup(old, new, subj, typ="stable", offset=0):
    """Two-session supersession: old fact, then new fact replaces it."""
    return [[F(old, subj, type=typ)], [F(new, subj, "SUPERSEDE", "f1", typ, offset)]]


ADDS = ["ADD"]          # an addition stored as a separate fact is also fine
MERGES = ["MERGE"]

# gold facts per session, in session order; fact ids are f1, f2, ... in that order
ANN = {
    1:  sup("User lives in Chennai", "User lives in Bangalore", "residence", offset=30),
    2:  sup("User works at Infosys as a data analyst", "User works at Zoho", "work"),
    3:  [[F("User loves coffee and drinks it every morning", "drink", type="preference")],
         [F("User does not drink coffee", "drink", "SUPERSEDE", "f1", "preference"),
          F("User drinks green tea", "drink", type="preference", alt=["MERGE"])]],
    4:  sup("User's phone is an iPhone 12", "User's phone is a Pixel 8", "devices", offset=7),
    5:  sup("User is vegetarian", "User is pescatarian", "food", "preference"),
    6:  sup("User's manager is Ravi", "User's manager is Sneha", "work"),
    7:  sup("User drives a Honda City", "User drives a Tata Nexon EV", "vehicles"),
    8:  sup("User is learning Spanish", "User is learning Japanese", "education"),
    9:  sup("User works out at 6 am every day", "User works out in the evening around 7 pm",
            "health", "preference"),
    10: sup("User is single", "User is engaged to Arjun", "relationship"),
    11: sup("User's main code editor is VS Code", "User's main code editor is Cursor", "tools",
            "preference"),
    12: sup("User lives in the college hostel", "User lives in a flat in Anna Nagar", "residence"),
    13: sup("User's laptop is a Dell XPS", "User's laptop is a MacBook Air", "devices"),
    14: sup("User is in the second year of B.Tech", "User is in the third year of B.Tech", "education"),
    15: [[F("User is training for a 10K run", "goals")],
         [F("User finished a 10K run", "achievements", type="event"),
          F("User is training for a half marathon", "goals", "SUPERSEDE", "f1")]],
    16: sup("User's best friend is Kavya", "User's best friend is Meera", "friends"),
    17: sup("User usually sleeps around 1 am", "User sleeps by 10:30 pm", "health", "preference"),
    18: sup("User's GitHub username is rishi-dev", "User's GitHub username is rishi-codes", "accounts"),
    19: sup("User plays badminton every weekend", "User swims on weekends", "hobbies", "preference"),
    20: sup("User's mobile network is Jio", "User's mobile network is Airtel", "devices"),
    # historical retrieval: same changes, "before" questions
    21: sup("User lives in Chennai", "User lives in Bangalore", "residence", offset=30),
    22: sup("User works at Infosys as a data analyst", "User works at Zoho", "work"),
    23: sup("User's phone is an iPhone 12", "User's phone is a Pixel 8", "devices", offset=7),
    24: sup("User's manager is Ravi", "User's manager is Sneha", "work"),
    25: sup("User drives a Honda City", "User drives a Tata Nexon EV", "vehicles"),
    26: sup("User is learning Spanish", "User is learning Japanese", "education"),
    27: sup("User's main code editor is VS Code", "User's main code editor is Cursor", "tools",
            "preference"),
    28: [[F("User lives in Chennai", "residence")],
         [F("User lives in Hyderabad", "residence", "SUPERSEDE", "f1")],
         [F("User lives in Pune", "residence", "SUPERSEDE", "f2")]],
    29: sup("User plays badminton every weekend", "User swims on weekends", "hobbies", "preference"),
    30: sup("User's mobile network is Jio", "User's mobile network is Airtel", "devices"),
    # expiration
    31: [[F("User is busy with exams this week", "schedule", type="temporary", until=7)]],
    32: [[F("User lives in Pune", "residence"),
          F("User is on vacation in Goa until Sunday", "travel", type="temporary", until=5)]],
    33: [[F("User is working from home this week", "schedule", type="temporary", until=7)]],
    34: [[F("User's sister is visiting this weekend", "family", type="temporary", until=3)]],
    35: [[F("User is fasting for the next 3 days", "health", type="temporary", until=3)]],
    36: [[F("User has an ML assignment due tomorrow", "schedule", type="temporary", until=1),
          F("User is swamped today", "schedule", type="temporary", until=1)]],
    37: [[F("User lives in Hyderabad", "residence"),
          F("User is in Mumbai this week for a hackathon", "travel", type="temporary", until=7)]],
    38: [[F("User is doing a no-sugar challenge this week", "health", type="temporary", until=7)]],
    # addition
    39: [[F("User has a dog named Buddy", "pets")],
         [F("User has a dog named Scout", "pets", "MERGE", "f1", alt=ADDS)]],
    40: [[F("User likes dosa", "food", type="preference")],
         [F("User likes biryani", "food", type="preference", alt=MERGES)],
         [F("User dislikes mushrooms", "food", type="preference", alt=MERGES)],
         [F("User loves filter coffee", "food", type="preference", alt=MERGES)]],
    41: [[F("User paints in free time", "hobbies", type="preference")],
         [F("User is learning guitar", "hobbies", "MERGE", "f1", "preference", alt=ADDS)],
         [F("User does yoga every morning", "hobbies", "MERGE", "f1", "preference", alt=ADDS)]],
    42: [[F("User speaks Telugu and English", "languages")],
         [F("User speaks Tamil", "languages", "MERGE", "f1", alt=ADDS)]],
    43: [[F("User has a brother named Karthik", "family")],
         [F("User has a younger sister named Ananya", "family", "MERGE", "f1", alt=ADDS)]],
    44: [[F("User built a weather app in Flutter", "projects", type="event")],
         [F("User is building a chess engine in Rust", "projects", "MERGE", "f1", alt=ADDS)]],
    45: [[F("User likes A. R. Rahman's music", "music", type="preference")],
         [F("User likes jazz", "music", "MERGE", "f1", "preference", alt=ADDS)],
         [F("User listens to lo-fi music", "music", "MERGE", "f1", "preference", alt=ADDS)]],
    # duplicate
    46: [[F("User lives in Chennai", "residence")], [F("User lives in Chennai", "residence", "NOOP", "f1")]],
    47: [[F("User loves coffee", "drink", type="preference")],
         [F("User's favourite drink is coffee", "drink", "NOOP", "f1", "preference", alt=MERGES)]],
    48: [[F("User has a dog named Buddy", "pets")], [F("User has a dog named Buddy", "pets", "NOOP", "f1")]],
    49: [[F("User is vegetarian", "food", type="preference")],
         [F("User does not eat meat", "food", "NOOP", "f1", "preference", alt=MERGES)]],
    50: [[F("User works at Infosys", "work")], [F("User works at Infosys", "work", "NOOP", "f1")]],
}

CATEGORY = {"current": "supersession", "before": "historical", "expired": "expiration",
            "merged": "addition", "duplicate": "duplicate"}
OVERRIDE = {40: "consolidation"}


def gold_state(sessions, final_day):
    st = {}
    for s in sessions:
        for f in s["facts"]:
            start = s["day"] - f.get("offset_days", 0)
            a, t = f["gold_action"], f.get("target")
            if a == "NOOP":
                continue
            if a in ("SUPERSEDE", "CORRECT"):
                st[t]["status"] = "historical" if a == "SUPERSEDE" else "corrected"
                st[t]["valid_to_day"] = start
            status = {"TENTATIVE": "tentative", "DISPUTE": "disputed"}.get(a, "current")
            end = f.get("until_day")
            if end is not None and end < final_day:
                status = "expired"
            st[f["fid"]] = {"fid": f["fid"], "status": status,
                            "valid_from_day": start, "valid_to_day": end}
    return list(st.values())


def build():
    out = []
    for old in map(json.loads, open(SRC)):
        ann = ANN[old["id"]]
        assert len(ann) == len(old["sessions"]), f"case {old['id']}: session count mismatch"
        n, sessions = 0, []
        for s, facts in zip(old["sessions"], ann):
            fs = []
            for f in facts:
                n += 1
                fs.append({"fid": f"f{n}", **f})
            sessions.append({"day": s["day"], "text": s["text"], "facts": fs})

        fids = {f["fid"] for s in sessions for f in s["facts"]}
        for s in sessions:
            for f in s["facts"]:
                assert f.get("target") is None or f["target"] in fids, f"case {old['id']}: bad target"

        stale = old["stale"] if isinstance(old["stale"], list) else ([old["stale"]] if old["stale"] else [])
        probe = {"day": old["ask_day"], "type": "history" if old["kind"] == "before" else "current",
                 "question": old["question"], "gold": old["gold"], "stale": stale}
        cat = OVERRIDE.get(old["id"], CATEGORY[old["kind"]])
        out.append({"id": f"dev-{old['id']:03d}", "category": cat, "sessions": sessions,
                    "gold_state": gold_state(sessions, old["ask_day"]), "probes": [probe]})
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
    print("\nExample:\n" + json.dumps(cases[0], indent=2, ensure_ascii=False))