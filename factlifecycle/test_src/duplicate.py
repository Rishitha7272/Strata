from authoring import C, F, P

CATEGORY = "duplicate"
PREFIX = "dup"


def D(fact, subj, said_old, said_new, q, gold, new_fact=None, day=30, typ="stable",
      action="NOOP", alt=None, note=""):
    """Two-session duplicate: the second statement adds nothing (NOOP) unless action says otherwise."""
    return C([(0, said_old, [F(fact, subj, type=typ)]),
              (day, said_new, [F(new_fact or fact, subj, action, "f1", typ, alt=alt)])],
             [P(day + 1, "current", q, gold)], note)


CASES = [
    D("User lives in Tiruppur", "residence", "I live in Tiruppur.", "Just so you know, I live in Tiruppur.",
      "Where do I live?", "Tiruppur"),
    D("User works at Tech Mahindra", "work", "I work at Tech Mahindra.", "Still at Tech Mahindra, by the way.",
      "Where do I work?", "Tech Mahindra", new_fact="User still works at Tech Mahindra", day=120),
    D("User's dog is called Sheru", "pets", "My dog is called Sheru.", "My dog is called Sheroo.",
      "What is my dog called?", "Sheru", new_fact="User's dog is called Sheroo",
      alt=["CORRECT"], note="spelling variant"),
    D("User does not drink alcohol", "health", "I don't drink alcohol.", "I'm a teetotaler.",
      "Do I drink alcohol?", "No", new_fact="User is a teetotaler", alt=["MERGE"], note="synonym"),
    D("User is 5 feet 8 inches tall", "personal", "I'm 5 feet 8 inches tall.", "I'm about 173 cm.",
      "How tall am I?", "5 feet 8 inches (about 173 cm)", new_fact="User is about 173 cm tall",
      alt=["MERGE"], note="different units"),
    D("User has two sisters", "family", "I have two sisters.", "I've got 2 sisters.",
      "How many sisters do I have?", "Two", new_fact="User has 2 sisters"),
    D("User's birthday is October 3", "personal", "My birthday is October 3.", "I was born on the 3rd of October.",
      "When is my birthday?", "October 3", new_fact="User was born on October 3", alt=["MERGE"]),

    C([(0, "I hate mornings. Mornings are the worst for me.",
        [F("User hates mornings", "personal", type="preference"),
         F("User finds mornings the worst", "personal", "NOOP", "f1", "preference", alt=["MERGE"])])],
      [P(1, "current", "How do I feel about mornings?", "I hate them")],
      note="duplicate inside one message"),

    C([(0, "I'm a chartered accountant.", [F("User is a chartered accountant", "work")]),
       (300, "As a chartered accountant, I find tax season stressful.",
        [F("User is a chartered accountant", "work", "NOOP", "f1"),
         F("User finds tax season stressful", "work", type="preference")])],
      [P(301, "current", "What is my profession?", "Chartered accountant"),
       P(301, "current", "How do I feel about tax season?", "Stressful")],
      note="long gap; the repeat comes with one genuinely new fact"),

    D("User's favourite colour is blue", "personal", "My favourite colour is blue.",
      "Blue has always been my favourite colour.", "What is my favourite colour?", "Blue", typ="preference"),
    D("User's hometown is Kollam", "origin", "My hometown is Kollam.", "I grew up in Kollam.",
      "Where is my hometown?", "Kollam", new_fact="User grew up in Kollam", alt=["MERGE"]),

    # ---- traps: near-duplicate with a new detail -> MERGE, not NOOP ----
    D("User works at Deloitte", "work", "I work at Deloitte.", "I work at Deloitte, in their audit team.",
      "Which team do I work in?", "The audit team at Deloitte",
      new_fact="User works in Deloitte's audit team", action="MERGE", note="adds team"),
    D("User has a sister", "family", "I have a sister.", "My sister's name is Revathi.",
      "What is my sister's name?", "Revathi", new_fact="User's sister is named Revathi",
      action="MERGE", note="adds name"),
    D("User lives in Thane", "residence", "I live in Thane.", "I live in Thane West, near the lake.",
      "Which part of Thane do I live in?", "Thane West, near the lake",
      new_fact="User lives in Thane West near the lake", action="MERGE", note="adds area"),

    D("User prefers window seats on flights", "travel", "I prefer window seats on flights.",
      "Always book me a window seat.", "Which seat do I prefer on flights?", "Window",
      typ="preference", note="restated as an instruction"),
    D("User drives a Hyundai Venue", "vehicles", "My car is a Hyundai Venue.", "Driving my Venue to work as usual.",
      "What car do I drive?", "Hyundai Venue"),
    D("User is a Python developer", "work", "I'm a Python developer.", "Python is my main language at work.",
      "What is my main programming language?", "Python",
      new_fact="User's main language at work is Python", alt=["MERGE"]),
    D("User studied at BITS Pilani", "education", "I studied at BITS Pilani.",
      "I'm a BITSian, from the Pilani campus.", "Where did I study?", "BITS Pilani", alt=["MERGE"]),

    C([(0, "I'm allergic to cat fur.", [F("User is allergic to cat fur", "health")]),
       (20, "I'm allergic to cat fur.", [F("User is allergic to cat fur", "health", "NOOP", "f1")]),
       (40, "Cat fur allergy, remember?", [F("User is allergic to cat fur", "health", "NOOP", "f1")])],
      [P(41, "current", "What am I allergic to?", "Cat fur")],
      note="stated three times; memory should hold one fact"),

    D("User's GitHub username is code-wizard", "accounts", "My GitHub username is code-wizard.",
      "github: Code-Wizard", "What is my GitHub username?", "code-wizard", note="case and format"),
    D("User speaks Odia and Bengali", "languages", "I speak Odia and Bengali.", "I speak Bengali and Odia.",
      "Which languages do I speak?", "Odia and Bengali", new_fact="User speaks Bengali and Odia",
      note="reordered"),

    D("User is a doctor", "work", "I'm a doctor.", "I'm a doctor, a pediatrician actually.",
      "What kind of doctor am I?", "A pediatrician", new_fact="User is a pediatrician",
      action="MERGE", note="adds speciality"),

    D("User lives in Ajmer", "residence", "I live in Ajmer now.", "I live in Ajmer now.",
      "Where do I live?", "Ajmer", day=50, note="'now' repeated; nothing changed"),
    D("User does not own a car", "vehicles", "I don't own a car.", "I have no car.",
      "Do I own a car?", "No", new_fact="User has no car"),
    D("User's manager is Kavitha", "work", "My manager is Kavitha.", "Kavitha is still my manager.",
      "Who is my manager?", "Kavitha", new_fact="User's manager is still Kavitha", day=90),
]