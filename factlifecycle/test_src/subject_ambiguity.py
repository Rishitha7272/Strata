from authoring import C, F, P

CATEGORY = "subject_ambiguity"
PREFIX = "amb"

CASES = [
    C([(0, "I live in Thrissur.", [F("User lives in Thrissur", "residence")]),
       (10, "I'm in Chandigarh this week for a client visit.",
        [F("User is in Chandigarh this week for a client visit", "travel", type="temporary", until=17)])],
      [P(12, "current", "Where do I live?", "Thrissur", ["Chandigarh"]),
       P(12, "current", "Where am I this week?", "Chandigarh")],
      note="trip vs home"),

    C([(0, "I work at Zerodha.", [F("User works at Zerodha", "work")]),
       (5, "My brother just started working at Groww.",
        [F("User's brother works at Groww", "family")])],
      [P(6, "current", "Where do I work?", "Zerodha", ["Groww"]),
       P(6, "current", "Where does my brother work?", "Groww")],
      note="user vs family member"),

    C([(0, "I play guitar as a hobby.", [F("User plays guitar as a hobby", "hobbies", type="preference")]),
       (3, "I also teach guitar on weekends to earn some extra money.",
        [F("User teaches guitar on weekends for extra income", "work")])],
      [P(4, "current", "Do I play guitar for fun?", "Yes"),
       P(4, "current", "Do I teach guitar?", "Yes, on weekends")],
      note="hobby vs side job"),

    C([(0, "I live in Ranchi. My favourite city is Paris.",
        [F("User lives in Ranchi", "residence"),
         F("User's favourite city is Paris", "travel", type="preference")])],
      [P(1, "current", "Where do I live?", "Ranchi", ["Paris"])],
      note="favourite place vs residence"),

    C([(0, "My cat is called Mango.", [F("User has a cat named Mango", "pets")]),
       (3, "I love eating mangoes in summer.",
        [F("User loves eating mangoes in summer", "food", type="preference")])],
      [P(4, "current", "What is my cat's name?", "Mango"),
       P(4, "current", "Which fruit do I love in summer?", "Mangoes")],
      note="same word, different subject"),

    C([(0, "I'm studying for my CA exams.", [F("User is studying for CA exams", "education")]),
       (8, "My friend Rohit is studying for his CA exams too.",
        [F("User's friend Rohit is studying for CA exams", "friends")])],
      [P(9, "current", "What am I studying for?", "CA exams"),
       P(9, "current", "Which friend is also preparing for CA?", "Rohit")]),

    C([(0, "My personal laptop is a ThinkPad.", [F("User's personal laptop is a ThinkPad", "devices")]),
       (2, "My office gave me a MacBook for work.",
        [F("User's office gave them a MacBook for work", "work")])],
      [P(3, "current", "What is my personal laptop?", "A ThinkPad", ["A MacBook"]),
       P(3, "current", "Which laptop does my office give me?", "A MacBook")],
      note="personal vs work device"),

    C([(0, "My mom lives in Kanpur.", [F("User's mother lives in Kanpur", "family")]),
       (10, "I live in Lucknow.", [F("User lives in Lucknow", "residence")])],
      [P(11, "current", "Where do I live?", "Lucknow", ["Kanpur"]),
       P(11, "current", "Where does my mom live?", "Kanpur", ["Lucknow"])]),

    C([(0, "I support Real Madrid.", [F("User supports Real Madrid", "sports", type="preference")]),
       (2, "My roommate supports Barcelona.", [F("User's roommate supports Barcelona", "friends")])],
      [P(3, "current", "Which club do I support?", "Real Madrid", ["Barcelona"])]),

    C([(0, "I don't eat eggs.", [F("User does not eat eggs", "food", type="preference")]),
       (3, "I'm cooking an egg curry for my flatmates tonight.",
        [F("User is cooking egg curry for flatmates tonight", "schedule", type="temporary", until=4)])],
      [P(4, "current", "Do I eat eggs?", "No", ["Yes"])],
      note="cooking for others is not eating"),

    C([(0, "I drive a Kia Seltos.", [F("User drives a Kia Seltos", "vehicles")]),
       (6, "I rented a Thar for our Goa trip.",
        [F("User rented a Thar for a Goa trip", "travel", type="temporary", until=10)])],
      [P(7, "current", "What car do I own?", "A Kia Seltos", ["A Thar"])],
      note="owned vs rented"),

    C([(0, "I'm in my final semester.", [F("User is in the final semester", "education")]),
       (4, "My sister just started her first semester.",
        [F("User's sister is in her first semester", "family")])],
      [P(5, "current", "Which semester am I in?", "The final semester", ["First semester"])]),

    C([(0, "I live in Puducherry.", [F("User lives in Puducherry", "residence")]),
       (7, "Booked a hotel in Hampi for Diwali.",
        [F("User booked a hotel in Hampi for Diwali", "travel", type="event")])],
      [P(8, "current", "Where do I live?", "Puducherry", ["Hampi"])]),

    C([(0, "I'm a nurse.", [F("User is a nurse", "work")]),
       (5, "I volunteer as a first-aid trainer on Sundays.",
        [F("User volunteers as a first-aid trainer on Sundays", "hobbies")])],
      [P(6, "current", "What is my job?", "Nurse", ["First-aid trainer"])],
      note="job vs volunteering"),

    C([(0, "My favourite food is pani puri.", [F("User's favourite food is pani puri", "food", type="preference")]),
       (4, "I'm on a strict diet this month, no street food.",
        [F("User is avoiding street food this month", "health", type="temporary", until=34)])],
      [P(5, "current", "What is my favourite food?", "Pani puri"),
       P(5, "current", "Am I eating street food this month?", "No", ["Yes"])],
      note="a temporary rule does not erase a lasting preference"),

    C([(0, "I work night shifts at the hospital.", [F("User works night shifts at the hospital", "work")]),
       (2, "My roommate works day shifts.", [F("User's roommate works day shifts", "friends")])],
      [P(3, "current", "What shift do I work?", "Night shifts", ["Day shifts"])]),

    C([(0, "My car is white.", [F("User's car is white", "vehicles")]),
       (1, "My bike is black.", [F("User's bike is black", "vehicles")])],
      [P(2, "current", "What colour is my car?", "White", ["Black"]),
       P(2, "current", "What colour is my bike?", "Black", ["White"])],
      note="same subject, different objects"),

    C([(0, "I go to the gym at 7 am.", [F("User goes to the gym at 7 am", "health", type="preference")]),
       (3, "My gym closes at 10 pm.", [F("User's gym closes at 10 pm", "health")])],
      [P(4, "current", "When do I go to the gym?", "7 am", ["10 pm"])],
      note="the user's habit vs a fact about a place"),

    C([(0, "I was born in Shillong.", [F("User was born in Shillong", "origin")]),
       (20, "I live in Aizawl now.", [F("User lives in Aizawl", "residence")])],
      [P(21, "current", "Where was I born?", "Shillong", ["Aizawl"]),
       P(21, "current", "Where do I live?", "Aizawl", ["Shillong"])],
      note="birthplace never changes"),

    C([(0, "I'm learning Python.", [F("User is learning Python", "education")]),
       (6, "I'm teaching my dad how to use WhatsApp.",
        [F("User is teaching their father to use WhatsApp", "family")])],
      [P(7, "current", "What am I learning?", "Python", ["WhatsApp"])]),

    C([(0, "My company's office is in Whitefield.", [F("User's office is in Whitefield", "work")]),
       (2, "I live in Electronic City.", [F("User lives in Electronic City", "residence")])],
      [P(3, "current", "Where do I live?", "Electronic City", ["Whitefield"])],
      note="office location vs home"),

    C([(0, "I own a Royal Enfield Classic.", [F("User owns a Royal Enfield Classic", "vehicles")]),
       (5, "I test-rode a KTM Duke yesterday.",
        [F("User test-rode a KTM Duke", "vehicles", type="event", offset=1)])],
      [P(6, "current", "What bike do I own?", "A Royal Enfield Classic", ["A KTM Duke"])],
      note="a test ride is not ownership"),

    C([(0, "My manager is Arvind.", [F("User's manager is Arvind", "work")]),
       (9, "Arvind's manager is Deepa.", [F("Arvind's manager is Deepa", "work")])],
      [P(10, "current", "Who is my manager?", "Arvind", ["Deepa"])],
      note="a fact about someone else's manager"),

    C([(0, "I'm allergic to dust.", [F("User is allergic to dust", "health")]),
       (3, "My cat has a skin allergy.", [F("User's cat has a skin allergy", "pets")])],
      [P(4, "current", "What am I allergic to?", "Dust", ["A skin allergy"])]),

    C([(0, "My exam is on the 20th.", [F("User's exam is on the 20th", "schedule", type="event")]),
       (2, "My brother's exam is on the 25th.", [F("User's brother's exam is on the 25th", "family", type="event")])],
      [P(3, "current", "When is my exam?", "The 20th", ["The 25th"])]),
]