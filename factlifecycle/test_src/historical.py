from authoring import C, F, P

CATEGORY = "historical"
PREFIX = "his"


def H(values, subj, saids, days, probes, note="", offsets=None):
    """A chain of values for one attribute; each new value supersedes the previous one."""
    offsets = offsets or [0] * len(values)
    sessions = []
    for i, (v, said, d, off) in enumerate(zip(values, saids, days, offsets)):
        f = F(v, subj) if i == 0 else F(v, subj, "SUPERSEDE", f"f{i}", offset=off)
        sessions.append((d, said, [f]))
    return C(sessions, probes, note)


CASES = [
    H(["User lives in Hubballi", "User lives in Belagavi", "User lives in Dharwad"], "residence",
      ["I live in Hubballi.", "Moved to Belagavi.", "Now I'm in Dharwad."], [0, 100, 250],
      [P(251, "history", "Where did I live before Dharwad?", "Belagavi", ["Dharwad"]),
       P(251, "history", "Where did I live first?", "Hubballi", ["Dharwad", "Belagavi"])]),
    H(["User works at Capgemini", "User works at Oracle"], "work",
      ["I work at Capgemini.", "Joined Oracle this month."], [0, 180],
      [P(181, "history", "Where did I work before Oracle?", "Capgemini", ["Oracle"])]),
    H(["User's phone is a Redmi Note 10", "User's phone is an iPhone 13"], "devices",
      ["My phone is a Redmi Note 10.", "Upgraded to an iPhone 13."], [0, 120],
      [P(121, "history", "What phone did I have before the iPhone?", "Redmi Note 10", ["iPhone 13"])]),
    H(["User's manager is Sunil", "User's manager is Rekha"], "work",
      ["My manager is Sunil.", "Rekha is my manager now."], [0, 90],
      [P(91, "history", "Who was my previous manager?", "Sunil", ["Rekha"])]),
    H(["User plays chess in free time", "User plays carrom in free time"], "hobbies",
      ["I play chess in my free time.", "I've switched to carrom."], [0, 60],
      [P(61, "history", "What did I play before carrom?", "Chess", ["Carrom"])]),

    C([(0, "I live in Lucknow; I used to live in Kanpur.",
        [F("User lives in Lucknow", "residence"), F("User used to live in Kanpur", "residence")])],
      [P(1, "history", "Where did I live before Lucknow?", "Kanpur", ["Lucknow"])],
      note="past stated directly"),

    H(["User lives in Panaji", "User lives in Margao"], "residence",
      ["I live in Panaji.", "Moved to Margao."], [0, 100],
      [P(200, "history", "Where was I living in February 2026?", "Panaji", ["Margao"])],
      note="date-based question"),
    H(["User works at Byju's", "User works at Unacademy"], "work",
      ["Working at Byju's.", "Joined Unacademy."], [0, 150],
      [P(200, "history", "Where was I working in March 2026?", "Byju's", ["Unacademy"])]),
    H(["User drives a Honda Amaze", "User drives a Toyota Hyryder"], "vehicles",
      ["I drive a Honda Amaze.", "Bought a Toyota Hyryder and sold the Amaze."], [0, 200],
      [P(201, "history", "What car did I drive before the Hyryder?", "Honda Amaze", ["Toyota Hyryder"])]),
    H(["User works at Zepto", "User works at Meesho", "User works at CRED"], "work",
      ["I work at Zepto.", "Moved to Meesho.", "I'm at CRED now."], [0, 150, 320],
      [P(321, "history", "Where did I work before Meesho?", "Zepto", ["CRED", "Meesho"]),
       P(321, "current", "Where do I work now?", "CRED", ["Meesho", "Zepto"])]),

    C([(0, "I'm dating Karan.", [F("User is dating Karan", "relationship")]),
       (100, "Karan and I broke up.", [F("User is no longer dating Karan", "relationship", "SUPERSEDE", "f1")]),
       (200, "I'm seeing someone new, Aditya.", [F("User is dating Aditya", "relationship", "SUPERSEDE", "f2")])],
      [P(201, "history", "Who was I dating before Aditya?", "Karan", ["Aditya"])]),

    H(["User lives in Erode", "User lives in Hosur"], "residence",
      ["I live in Erode.", "Moved to Hosur."], [0, 365],
      [P(366, "history", "How long did I live in Erode?", "About a year", [])], note="duration"),
    H(["User uses a Samsung Galaxy A54", "User uses an iPhone 14"], "devices",
      ["I use a Samsung Galaxy A54.", "Switched to an iPhone 14."], [0, 90],
      [P(91, "history", "Have I always used an iPhone?", "No, I used a Samsung Galaxy A54 before", ["Yes"])]),
    H(["User is on the payments team", "User is on the search team"], "work",
      ["I'm on the payments team.", "Moved to the search team."], [0, 120],
      [P(121, "history", "Which team was I on before search?", "Payments", ["Search"])]),
    H(["User is doing a diploma in civil engineering", "User is doing a B.E. in civil engineering"],
      "education", ["I'm doing a diploma in civil engineering.", "Now doing a B.E. in civil through lateral entry."],
      [0, 400], [P(401, "history", "What was I studying before the B.E.?", "A diploma in civil engineering",
                    ["B.E."])]),
    H(["User lives in Kakkanad", "User lives in Edappally"], "residence",
      ["I live in Kakkanad.", "Moved to Edappally."], [0, 150],
      [P(151, "history", "Which area did I live in before Edappally?", "Kakkanad", ["Edappally"])]),
    H(["User's favourite artist is Coldplay", "User's favourite artist is Prateek Kuhad"], "music",
      ["My favourite band is Coldplay.", "Prateek Kuhad is my favourite now."], [0, 80],
      [P(81, "history", "Who was my favourite artist before Prateek Kuhad?", "Coldplay", ["Prateek Kuhad"])]),

    C([(0, "I work at Mphasis.", [F("User works at Mphasis", "work")]),
       (2, "Correction: Hexaware, not Mphasis.", [F("User works at Hexaware", "work", "CORRECT", "f1")]),
       (100, "Moved to Persistent.", [F("User works at Persistent", "work", "SUPERSEDE", "f2")])],
      [P(101, "history", "Where did I work before Persistent?", "Hexaware", ["Mphasis"])],
      note="history must skip the corrected value"),

    H(["User lives in Raipur", "User lives in Bilaspur"], "residence",
      ["I live in Raipur.", "Moved to Bilaspur last week."], [0, 150],
      [P(151, "history", "When did I move to Bilaspur?", "Around 24 May 2026", [])],
      offsets=[0, 7], note="date of a change"),
    H(["User works out at Cult.fit", "User works out at a yoga studio"], "health",
      ["I work out at Cult.fit.", "Switched to a yoga studio."], [0, 70],
      [P(71, "history", "Where did I work out before the yoga studio?", "Cult.fit", ["Yoga studio"])]),

    C([(0, "I have a goldfish named Nemo.", [F("User has a goldfish named Nemo", "pets")]),
       (90, "Nemo passed away; we got a betta fish named Blue.",
        [F("User no longer has Nemo", "pets", "SUPERSEDE", "f1"),
         F("User has a betta fish named Blue", "pets")])],
      [P(91, "history", "What fish did I have before Blue?", "A goldfish named Nemo", ["Blue"])]),

    H(["User is class representative", "User is a student council member"], "education",
      ["I'm the class representative.", "I joined the student council and gave up being class rep."],
      [0, 120], [P(121, "history", "What role did I have before the student council?",
                   "Class representative", ["Student council member"])]),
    H(["User's internet provider is Hathway", "User's internet provider is Tata Play Fiber"], "devices",
      ["My internet provider is Hathway.", "Switched to Tata Play Fiber."], [0, 60],
      [P(61, "history", "Which internet provider did I have before Tata Play Fiber?", "Hathway",
         ["Tata Play Fiber"])]),
    H(["User lives in Alwar", "User lives in Kota"], "residence",
      ["I live in Alwar.", "Moved to Kota for coaching."], [0, 100],
      [P(101, "history", "Did I ever live in Alwar?", "Yes, before moving to Kota", ["No"])]),
    H(["User lives in Nashik", "User lives in Aurangabad", "User lives in Kolhapur"], "residence",
      ["I live in Nashik.", "Moved to Aurangabad.", "Now in Kolhapur."], [0, 100, 220],
      [P(221, "history", "Where did I live between Nashik and Kolhapur?", "Aurangabad",
         ["Nashik", "Kolhapur"])]),
]
