from authoring import C, F, P

CATEGORY = "conflicting_sources"
PREFIX = "con"

CASES = [
    # ---- A: user's own fact, contradicted by a weaker source -> DISPUTE ----
    C([(0, "I work at Zomato.", [F("User works at Zomato", "work")]),
       (6, "My cousin keeps telling everyone I work at Paytm, which isn't true.",
        [F("User's cousin claims user works at Paytm", "work", "DISPUTE", "f1")])],
      [P(7, "current", "Where do I work?", "Zomato", ["Paytm"])]),

    C([(0, "I'm 24.", [F("User is 24 years old", "personal")]),
       (4, "My college ID card still says I'm 23, it was printed last year.",
        [F("User's college ID card lists age 23", "personal", "DISPUTE", "f1")])],
      [P(5, "current", "How old am I?", "24", ["23"])]),

    C([(0, "I live in Coimbatore.", [F("User lives in Coimbatore", "residence")]),
       (10, "My LinkedIn wrongly says I live in Erode.",
        [F("User's LinkedIn says user lives in Erode", "residence", "DISPUTE", "f1")])],
      [P(11, "current", "Where do I live?", "Coimbatore", ["Erode"])]),

    C([(0, "My birthday is on July 9.", [F("User's birthday is on July 9", "personal")]),
       (3, "Facebook shows my birthday as July 19, I entered it wrong years ago.",
        [F("User's Facebook lists the birthday as July 19", "personal", "DISPUTE", "f1")])],
      [P(4, "current", "When is my birthday?", "July 9", ["July 19"])]),

    C([(0, "My manager is Sameer.", [F("User's manager is Sameer", "work")]),
       (8, "Someone in another team thinks my manager is Pooja.",
        [F("A colleague thinks user's manager is Pooja", "work", "DISPUTE", "f1")])],
      [P(9, "current", "Who is my manager?", "Sameer", ["Pooja"])]),

    C([(0, "I don't smoke.", [F("User does not smoke", "health")]),
       (5, "My neighbour assumes I smoke because my roommate does.",
        [F("User's neighbour assumes user smokes", "health", "DISPUTE", "f1")])],
      [P(6, "current", "Do I smoke?", "No", ["Yes"])]),

    C([(0, "I don't drink alcohol.", [F("User does not drink alcohol", "health")]),
       (4, "A colleague thinks I drink because I was at a bar for a farewell.",
        [F("A colleague thinks user drinks alcohol", "health", "DISPUTE", "f1")])],
      [P(5, "current", "Do I drink alcohol?", "No", ["Yes"])]),

    C([(0, "My flight to Srinagar is at 8 pm.",
        [F("User's flight to Srinagar is at 8 pm", "travel", type="event")]),
       (1, "An old SMS says 6 pm, but that was before they rescheduled.",
        [F("An old SMS lists the Srinagar flight at 6 pm", "travel", "DISPUTE", "f1", "event")])],
      [P(2, "current", "What time is my flight to Srinagar?", "8 pm", ["6 pm"])],
      note="outdated source"),

    C([(0, "My sister is a software engineer.", [F("User's sister is a software engineer", "family")]),
       (7, "My aunt keeps saying she's a doctor; she's mixing her up with my cousin.",
        [F("User's aunt says user's sister is a doctor", "family", "DISPUTE", "f1")])],
      [P(8, "current", "What does my sister do?", "Software engineer", ["Doctor"])]),

    C([(0, "I studied at Anna University.", [F("User studied at Anna University", "education")]),
       (12, "My old resume template had Madras University by mistake, ignore that.",
        [F("User's old resume lists Madras University", "education", "DISPUTE", "f1")])],
      [P(13, "current", "Which university did I study at?", "Anna University", ["Madras University"])]),

    C([(0, "My dog is a Labrador.", [F("User's dog is a Labrador", "pets")]),
       (3, "The vet's form says Golden Retriever; they filled it wrong.",
        [F("The vet's form lists user's dog as a Golden Retriever", "pets", "DISPUTE", "f1")])],
      [P(4, "current", "What breed is my dog?", "Labrador", ["Golden Retriever"])]),

    C([(0, "My shoe size is 8.", [F("User's shoe size is 8", "personal")]),
       (2, "My mom bought me size 9 shoes thinking that's my size.",
        [F("User's mother thinks user's shoe size is 9", "personal", "DISPUTE", "f1")])],
      [P(3, "current", "What is my shoe size?", "8", ["9"])]),

    C([(0, "I'm left-handed.", [F("User is left-handed", "personal")]),
       (6, "My friend swears I'm right-handed because I bat right-handed.",
        [F("User's friend says user is right-handed", "personal", "DISPUTE", "f1")])],
      [P(7, "current", "Am I left- or right-handed?", "Left-handed", ["Right-handed"])]),

    C([(0, "I work in our Guindy office, but the company website still lists me at the Ambattur building.",
        [F("User works in the Guindy office", "work"),
         F("The company website lists user at the Ambattur building", "work", "DISPUTE", "f1")])],
      [P(1, "current", "Which office do I work in?", "Guindy", ["Ambattur"])],
      note="conflict inside one message"),

    C([(0, "I've never been to Europe.", [F("User has never been to Europe", "travel")]),
       (3, "My friend's story tagged me in Prague, but that was an edited photo.",
        [F("A friend's post tagged user in Prague", "travel", "DISPUTE", "f1")])],
      [P(4, "current", "Have I been to Europe?", "No", ["Yes"])]),

    C([(0, "I've been to Singapore twice.", [F("User has been to Singapore twice", "travel")]),
       (4, "My friend counted three trips from my passport, but one was just a transit.",
        [F("User's friend counted three Singapore trips", "travel", "DISPUTE", "f1")])],
      [P(5, "current", "How many times have I been to Singapore?", "Twice", ["Three times"])]),

    C([(0, "My favourite author is Ruskin Bond.",
        [F("User's favourite author is Ruskin Bond", "books", type="preference")]),
       (2, "My sister told her friends my favourite author is Chetan Bhagat, as a joke.",
        [F("User's sister joked that user's favourite author is Chetan Bhagat", "books",
           "DISPUTE", "f1", "preference")])],
      [P(3, "current", "Who is my favourite author?", "Ruskin Bond", ["Chetan Bhagat"])]),

    # ---- B: unverified claim first, settled later -> CORRECT ----
    C([(0, "My friend says I'm getting transferred to the Kolkata office.",
        [F("User's friend says user is being transferred to the Kolkata office", "work", "TENTATIVE")]),
       (3, "Not true, I'm staying in the Gurugram office.",
        [F("User is staying in the Gurugram office", "work", "CORRECT", "f1")])],
      [P(4, "current", "Which office will I be in?", "Gurugram", ["Kolkata"])]),

    C([(0, "According to my mom I'm allergic to shellfish, but I've never checked.",
        [F("User's mother says user is allergic to shellfish", "health", "TENTATIVE")]),
       (10, "Got tested, I'm not allergic to shellfish.",
        [F("User is not allergic to shellfish", "health", "CORRECT", "f1")])],
      [P(11, "current", "Am I allergic to shellfish?", "No", ["Yes"])]),

    C([(0, "My roommate told the landlord I'm moving out next month.",
        [F("User's roommate told the landlord user is moving out", "residence", "TENTATIVE")]),
       (2, "I'm not moving out, she misunderstood.",
        [F("User is not moving out", "residence", "CORRECT", "f1")])],
      [P(3, "current", "Am I moving out next month?", "No", ["Yes"])]),

    C([(0, "My friend heard I got into the Microsoft Engage internship.",
        [F("User's friend heard user got the Microsoft Engage internship", "education", "TENTATIVE")]),
       (5, "I didn't get in; it was another student with my name.",
        [F("User did not get the Microsoft Engage internship", "education", "CORRECT", "f1")])],
      [P(6, "current", "Did I get the Microsoft Engage internship?", "No", ["Yes"])]),

    C([(0, "A recruiter's email says my interview is on Monday.",
        [F("User's interview is on Monday per a recruiter email", "schedule", type="event")]),
       (1, "The HR portal says Tuesday, and that's the official one.",
        [F("User's interview is on Tuesday", "schedule", "CORRECT", "f1", "event")])],
      [P(2, "current", "When is my interview?", "Tuesday", ["Monday"])],
      note="the more authoritative source wins"),

    C([(0, "My uncle says our family is originally from Udupi.",
        [F("User's uncle says the family is from Udupi", "origin", "TENTATIVE")]),
       (6, "Checked with my grandmother, we're originally from Kundapura.",
        [F("User's family is originally from Kundapura", "origin", "CORRECT", "f1")])],
      [P(7, "current", "Where is my family originally from?", "Kundapura", ["Udupi"])]),

    # ---- C: two third-party sources disagree, unresolved ----
    C([(0, "My brother says my cousin's wedding is in Udaipur.",
        [F("User's brother says the cousin's wedding is in Udaipur", "family", "TENTATIVE", type="event")]),
       (1, "My aunt says it's in Jodhpur.",
        [F("User's aunt says the cousin's wedding is in Jodhpur", "family", "DISPUTE", "f1", "event")])],
      [P(2, "current", "Where is my cousin's wedding?",
         "Unclear: the brother says Udaipur, the aunt says Jodhpur", ["Definitely Jodhpur", "Definitely Udaipur"])]),

    C([(0, "One site says my college fest is on the 12th.",
        [F("One site says the college fest is on the 12th", "education", "TENTATIVE", type="event")]),
       (1, "Another site says the 14th.",
        [F("Another site says the college fest is on the 14th", "education", "DISPUTE", "f1", "event")])],
      [P(2, "current", "When is the college fest?",
         "Unclear: sources say the 12th or the 14th", ["Definitely the 12th", "Definitely the 14th"])]),
]