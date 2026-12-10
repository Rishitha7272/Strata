import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from contradiction import nli_probs  # noqa: E402
from features import FEATURE_ORDER, to_vector  # noqa: E402
from policy_learned import CUE_ORDER, cue_vector  # noqa: E402
from vector_index import embed  # noqa: E402

random.seed(7)
OUT = Path(__file__).parent / "dataset.csv"
ROUNDS = 30

# (subject, type, template, values, what-the-user-said templates)
REPLACE = [
    ("residence", "stable", "User lives in {}", ["Chennai", "Bangalore", "Hyderabad", "Pune", "Mumbai", "Delhi", "Kochi", "Jaipur"],
     ["I moved to {new}.", "Relocated to {new} last month.", "I live in {new} now."]),
    ("work", "stable", "User works at {}", ["Infosys", "TCS", "Zoho", "Wipro", "Google", "Flipkart", "Swiggy", "Accenture"],
     ["I joined {new}.", "Switched jobs, I'm at {new} now.", "Left {old}, I work at {new} now."]),
    ("devices", "stable", "User's phone is a {}", ["iPhone 12", "Pixel 8", "OnePlus 11", "Galaxy S23"],
     ["Switched to a {new}.", "Got a {new} and sold the {old}."]),
    ("tools", "preference", "User's main code editor is {}", ["VS Code", "Cursor", "PyCharm", "Vim", "Sublime Text"],
     ["I use {new} now.", "Moved from {old} to {new}."]),
    ("food", "preference", "User is {}", ["vegetarian", "vegan", "pescatarian", "eggetarian"],
     ["I'm {new} now.", "I changed my diet, I'm {new} these days."]),
    ("education", "stable", "User is in {} year of B.Tech", ["first", "second", "third", "final"],
     ["Just started my {new} year.", "I'm in {new} year now."]),
    ("work", "stable", "User's manager is {}", ["Ravi", "Sneha", "Arjun", "Priya", "Kiran"],
     ["{old} left, my new manager is {new}.", "My manager changed to {new}."]),
    ("devices", "stable", "User's mobile network is {}", ["Jio", "Airtel", "Vi", "BSNL"],
     ["Ported my number to {new}.", "I'm on {new} now."]),
    ("hobbies", "preference", "User plays {} on weekends", ["badminton", "cricket", "football", "tennis"],
     ["Stopped {old}, I play {new} now.", "Switched from {old} to {new}."]),
    ("vehicles", "stable", "User drives a {}", ["Honda City", "Tata Nexon", "Maruti Swift", "Hyundai Creta"],
     ["Sold the {old} and bought a {new}.", "I drive a {new} now."]),
    ("relationship", "stable", "User is {}", ["single", "engaged", "married"],
     ["I got {new}!", "Big news, I'm {new}."]),
]
ADD = [
    ("pets", "stable", "User has a dog named {}", ["Buddy", "Scout", "Max", "Bruno", "Coco", "Rocky"],
     ["Got another dog, {new}.", "We adopted a second dog named {new}."]),
    ("family", "stable", "User has a sibling named {}", ["Karthik", "Ananya", "Rahul", "Divya", "Meera"],
     ["I also have a sibling, {new}.", "My other sibling is {new}."]),
    ("languages", "stable", "User speaks {}", ["Telugu", "Tamil", "Hindi", "English", "Kannada", "French"],
     ["I speak {new} too.", "I've also become fluent in {new}."]),
    ("hobbies", "preference", "User enjoys {}", ["painting", "yoga", "guitar", "chess", "cycling", "reading"],
     ["I've also started {new}.", "{new} is another hobby of mine."]),
    ("music", "preference", "User likes {} music", ["jazz", "lo-fi", "classical", "rock", "indie"],
     ["I'm also into {new} lately.", "Getting into {new} as well."]),
    ("projects", "event", "User built a {}", ["weather app", "chess engine", "portfolio site", "chatbot"],
     ["I also built a {new}.", "Another project: I built a {new}."]),
]
NEGATIONS = [
    ("drink", "preference", "User drinks coffee", "User does not drink coffee", "I quit coffee."),
    ("hobbies", "preference", "User plays badminton every weekend", "User does not play badminton", "I stopped playing badminton."),
    ("education", "stable", "User is learning Spanish", "User is no longer learning Spanish", "Gave up Spanish."),
    ("friends", "stable", "User's best friend is Kavya", "User is no longer close friends with Kavya", "Kavya and I drifted apart."),
    ("health", "preference", "User goes to the gym daily", "User no longer goes to the gym", "I stopped going to the gym."),
    ("food", "preference", "User eats meat", "User does not eat meat anymore", "I gave up meat."),
]
# same subject, but separate facts that should both stay (label NONE)
SEPARATE = [
    ("food", "preference", ["User likes dosa", "User likes biryani", "User dislikes mushrooms",
                            "User loves filter coffee", "User likes paneer"]),
    ("hobbies", "preference", ["User paints in free time", "User reads novels", "User goes cycling"]),
    ("work", "stable", ["User works at Zoho", "User's manager is Sneha", "User works remotely on Fridays"]),
    ("family", "stable", ["User has a brother named Karthik", "User's mother is a teacher",
                          "User's sister lives in Delhi"]),
]
# additions phrased with misleading "replace" words, so cues aren't perfect labels
NO_CUE_ADD = ["I just started with {new}.", "{new} joined us recently.", "I have {new} now."]
CITIES = REPLACE[0][3]


def typo(s: str) -> str:
    i = random.randrange(5, len(s) - 2)
    return s[:i] + s[i + 1] + s[i] + s[i + 2:]


def generate() -> list[dict]:
    out = []

    def add(old, otype, new, ntype, same, flag, said, label, group):
        out.append(dict(old=old, old_type=otype, new=new, new_type=ntype, same=same,
                        flag=flag, said=said, label=label, group=group))

    for _ in range(ROUNDS):
        for subj, typ, tpl, vals, saids in REPLACE:
            o, n = random.sample(vals, 2)
            said = f"{n}." if random.random() < 0.25 else random.choice(saids).format(old=o, new=n)
            add(tpl.format(o), typ, tpl.format(n), typ, True, random.random() < 0.85,
                said, "ARCHIVE", "replace")
        for subj, typ, tpl, vals, saids in ADD:
            o, n = random.sample(vals, 2)
            pool = NO_CUE_ADD if random.random() < 0.25 else saids
            add(tpl.format(o), typ, tpl.format(n), typ, True, random.random() < 0.15,
                random.choice(pool).format(old=o, new=n), "UPDATE", "add")
        for _ in range(2):  # same subject, separate facts
            subj, typ, facts = random.choice(SEPARATE)
            o, n = random.sample(facts, 2)
            add(o, typ, n, typ, True, random.random() < 0.15, n + ".", "NONE", "separate")
        for _ in range(2):  # duplicates / typos
            subj, typ, tpl, vals, _s = random.choice(REPLACE + ADD)
            v = random.choice(vals)
            old = tpl.format(v)
            new = old if random.random() < 0.6 else typo(old)
            add(old, typ, new, typ, True, random.random() < 0.3,
                random.choice([f"Yeah, still {v}.", f"Just so you know, {v}.", f"Reminder: {v}."]),
                "NOOP", "same")
        subj, typ, old, new, said = random.choice(NEGATIONS)
        add(old, typ, new, typ, True, random.random() < 0.6, said, "ARCHIVE", "negation")
        for _ in range(3):  # unrelated
            a, b = random.sample(REPLACE + ADD, 2)
            va, vb = random.choice(a[3]), random.choice(b[3])
            add(a[2].format(va), a[1], b[2].format(vb), b[1], False, random.random() < 0.2,
                random.choice(b[4]).format(old=vb, new=vb), "NONE", "unrelated")
        c1, c2 = random.sample(CITIES, 2)  # temporary vs stable
        add(f"User lives in {c1}", "stable", f"User is in {c2} this week for a conference", "temporary",
            random.random() < 0.3, random.random() < 0.3,
            f"I'm in {c2} this week for a conference.", "NONE", "temporary")
    return out


def featurize(rows: list[dict]) -> list[dict]:
    olds, news = [r["old"] for r in rows], [r["new"] for r in rows]
    vo, vn = np.array(embed(olds)), np.array(embed(news))
    sims = (vo * vn).sum(axis=1)

    pairs = []
    for o, n in zip(olds, news):
        pairs += [(o, n), (n, o)]
    p = nli_probs(pairs)

    out = []
    for i, r in enumerate(rows):
        a, b = p[2 * i], p[2 * i + 1]
        c = max(a["contradiction"], b["contradiction"])
        e = min(a["entailment"], b["entailment"])
        age = random.randint(1, 400)
        f = {
            "similarity": float(sims[i]), "contradiction": c, "entailment": e,
            "neutral": max(0.0, 1 - c - e),
            "same_subject": int(r["same"]), "replaces_previous": int(r["flag"]),
            "age_days": age, "access_count": random.randint(0, 15),
            "days_since_access": random.randint(0, age),
            "old_type": r["old_type"], "old_confidence": random.uniform(0.7, 1.0),
            "new_type": r["new_type"], "new_confidence": random.uniform(0.7, 1.0),
            "subject_fragments": random.randint(1, 4),
        }
        x = to_vector(f) + cue_vector(r["said"], r["new"])
        out.append({**dict(zip(FEATURE_ORDER + CUE_ORDER, x)),
                    "label": r["label"], "group": r["group"],
                    "old": r["old"], "new": r["new"], "said": r["said"]})
    return out


if __name__ == "__main__":
    rows = featurize(generate())
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(f"Saved {len(rows)} rows → {OUT}")
    print("labels:", dict(Counter(r["label"] for r in rows)))
    print("groups:", dict(Counter(r["group"] for r in rows)))
    print("Step 12a OK")