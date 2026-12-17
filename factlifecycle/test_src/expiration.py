from authoring import C, F, P

CATEGORY = "expiration"
PREFIX = "exp"
ENDED = "No current information; that has ended"


def E(said, fact, subj, until, probes, stable=None, note=""):
    """Temporary fact said on day 0 (optionally with a stable fact first in the same message)."""
    facts = []
    if stable:
        facts.append(F(stable[0], stable[1]))
    facts.append(F(fact, subj, type="temporary", until=until))
    return C([(0, said, facts)], probes, note)


CASES = [
    E("I'm on leave till Friday.", "User is on leave until Friday", "work", 4,
      [P(10, "current", "Am I on leave?", ENDED, ["Yes"])]),
    E("I live in Bhubaneswar, but I'm working from Goa for the next two weeks.",
      "User is working from Goa for two weeks", "travel", 14,
      [P(20, "current", "Where am I working from?", "No current information; the Goa stint has ended", ["Goa"]),
       P(20, "current", "Where do I live?", "Bhubaneswar")],
      stable=("User lives in Bhubaneswar", "residence")),
    E("My parents are staying with me this month.", "User's parents are staying with the user this month",
      "family", 30, [P(40, "current", "Are my parents staying with me?", ENDED, ["Yes"])]),
    E("I've got a cold, staying home today.", "User has a cold and is staying home today", "health", 1,
      [P(5, "current", "Am I sick at home?", ENDED, ["Yes"])]),
    E("Exam week, no gaming till the 15th.", "User is not gaming until the 15th", "schedule", 15,
      [P(20, "current", "Am I avoiding gaming?", ENDED, ["Yes"])]),
    E("I'm in Shimla on a trek until Sunday.", "User is trekking in Shimla until Sunday", "travel", 4,
      [P(2, "current", "Where am I right now?", "Shimla"),
       P(9, "current", "Am I still in Shimla?", ENDED, ["Yes"])], note="valid before, ended after"),
    E("Doing a 30-day no-caffeine challenge.", "User is on a 30-day no-caffeine challenge", "health", 30,
      [P(15, "current", "Am I avoiding caffeine?", "Yes"),
       P(45, "current", "Am I still avoiding caffeine?", ENDED, ["Yes"])]),
    E("I drive a Skoda Kushaq; it's at the service centre for three days.",
      "User's car is at the service centre for three days", "vehicles", 3,
      [P(7, "current", "Is my car at the service centre?", ENDED, ["Yes"]),
       P(7, "current", "What car do I drive?", "Skoda Kushaq")],
      stable=("User drives a Skoda Kushaq", "vehicles")),
    E("I'm fasting for Navratri this week.", "User is fasting for Navratri this week", "health", 9,
      [P(15, "current", "Am I fasting?", ENDED, ["Yes"])]),
    E("I work as a security analyst, and I'm on night shift for the next two weeks.",
      "User is on night shift for two weeks", "work", 14,
      [P(21, "current", "Am I on night shift?", ENDED, ["Yes"]),
       P(21, "current", "What is my job?", "Security analyst")],
      stable=("User works as a security analyst", "work")),
    E("The library is my study spot this semester.", "User studies at the library this semester",
      "education", 120,
      [P(60, "current", "Where do I study this semester?", "The library"),
       P(150, "current", "Do I still study at the library this semester?", ENDED, ["Yes"])]),
    E("Babysitting my niece this weekend.", "User is babysitting their niece this weekend", "family", 2,
      [P(6, "current", "Am I babysitting this weekend?", ENDED, ["Yes"])]),

    C([(0, "I'm busy with client audits this week.",
        [F("User is busy with client audits this week", "work", type="temporary", until=7)]),
       (14, "Busy with audits again this week.",
        [F("User is busy with client audits again this week", "work", type="temporary", until=21)])],
      [P(16, "current", "Am I busy with audits?", "Yes")], note="renewed temporary fact"),

    C([(0, "I'm in Kolkata for a conference till the 20th.",
        [F("User is in Kolkata for a conference", "travel", type="temporary", until=20)]),
       (3, "The conference got cancelled, I'm back home.",
        [F("User is back home", "travel", "SUPERSEDE", "f1")])],
      [P(4, "current", "Where am I?", "Back home", ["Kolkata"])], note="ends early, stated explicitly"),

    C([(0, "Taking a break from social media for two weeks.",
        [F("User is on a two-week social media break", "habits", type="temporary", until=14)]),
       (5, "Ended my social media break early.",
        [F("User has ended the social media break", "habits", "SUPERSEDE", "f1")])],
      [P(6, "current", "Am I on a social media break?", "No", ["Yes"])], note="ends early"),

    E("My sister's exams are this week, so I'm helping her study.",
      "User is helping their sister study this week", "family", 7,
      [P(12, "current", "Am I helping my sister study?", ENDED, ["Yes"])]),
    E("Using my dad's laptop for about five days till mine is repaired.",
      "User is using their father's laptop for five days", "devices", 5,
      [P(10, "current", "Whose laptop am I using?", "No current information; the borrowed laptop period ended",
         ["My dad's"])]),
    E("I live in Siliguri; tonight I'm staying at a hotel in Gangtok.",
      "User is staying at a hotel in Gangtok tonight", "travel", 1,
      [P(3, "current", "Where am I staying?", "No current information about a hotel stay; I live in Siliguri",
         ["Gangtok"]),
       P(3, "current", "Where do I live?", "Siliguri")],
      stable=("User lives in Siliguri", "residence")),
    E("I have a deadline on Thursday, so I'm working late till then.",
      "User is working late until Thursday", "work", 3,
      [P(8, "current", "Am I working late?", ENDED, ["Yes"])]),
    E("My office is closed for renovation this week, so I'm working from a co-working space.",
      "User is working from a co-working space this week", "work", 7,
      [P(3, "current", "Where am I working this week?", "A co-working space"),
       P(10, "current", "Am I still at the co-working space?", ENDED, ["Yes"])]),
    E("Visiting my grandparents in Kumbakonam for Pongal, back in four days.",
      "User is visiting grandparents in Kumbakonam for Pongal", "travel", 4,
      [P(9, "current", "Am I in Kumbakonam?", ENDED, ["Yes"])]),

    C([(0, "My phone is a Realme GT.", [F("User's phone is a Realme GT", "devices")]),
       (10, "It broke, so I'm using an old Nokia for a few days.",
        [F("User is temporarily using an old Nokia", "devices", type="temporary", until=15)])],
      [P(20, "current", "What phone do I use?", "Realme GT", ["Nokia"])],
      note="temporary stand-in must not replace the owned phone"),

    E("I'm a senior engineer, and I'm acting team lead this month while Harish is on leave.",
      "User is acting team lead this month", "work", 30,
      [P(40, "current", "Am I the acting team lead?", ENDED, ["Yes"]),
       P(40, "current", "What is my role?", "Senior engineer")],
      stable=("User is a senior engineer", "work")),
    E("Free all weekend, no plans.", "User is free this weekend", "schedule", 2,
      [P(5, "current", "Am I free this weekend?", "No current information about this weekend", ["Yes"])]),
    E("Fasting for Ramzan this month.", "User is fasting for Ramzan this month", "health", 30,
      [P(35, "current", "Am I fasting?", ENDED, ["Yes"])]),
]