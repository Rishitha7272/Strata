from authoring import NEVER, C, F, P

CATEGORY = "correction"
PREFIX = "cor"

CASES = [
    C([(0, "I'm 22 years old.", [F("User is 22 years old", "personal")]),
       (3, "Sorry, I got that wrong earlier, I'm actually 21.",
        [F("User is 21 years old", "personal", "CORRECT", "f1")])],
      [P(4, "current", "How old am I?", "21", ["22"])]),

    C([(0, "My hometown is Madurai.", [F("User's hometown is Madurai", "origin")]),
       (1, "Wait, I mixed that up. My hometown is Tirunelveli, not Madurai.",
        [F("User's hometown is Tirunelveli", "origin", "CORRECT", "f1")])],
      [P(2, "current", "What is my hometown?", "Tirunelveli", ["Madurai"]),
       P(2, "history", "Was Madurai ever my hometown?", NEVER, ["Yes"])]),

    C([(0, "I work at Freshworks as a QA engineer.",
        [F("User works at Freshworks as a QA engineer", "work")]),
       (10, "Correction: I'm at Razorpay, not Freshworks. I misspoke earlier.",
        [F("User works at Razorpay as a QA engineer", "work", "CORRECT", "f1")])],
      [P(11, "current", "Where do I work?", "Razorpay", ["Freshworks"]),
       P(11, "history", "Did I ever work at Freshworks?", NEVER, ["Yes"])]),

    C([(0, "My birthday is on March 14, no wait, it's March 4.",
        [F("User's birthday is on March 14", "personal"),
         F("User's birthday is on March 4", "personal", "CORRECT", "f1")])],
      [P(1, "current", "When is my birthday?", "March 4", ["March 14"])],
      note="correction inside one message"),

    C([(0, "My cat's name is Biscuit.", [F("User has a cat named Biscuit", "pets")]),
       (5, "I typed it wrong before, my cat is called Brisket.",
        [F("User has a cat named Brisket", "pets", "CORRECT", "f1")])],
      [P(6, "current", "What's my cat's name?", "Brisket", ["Biscuit"])]),

    C([(0, "I graduate in 2027.", [F("User graduates in 2027", "education")]),
       (20, "Small fix: my graduation year is 2028, not 2027.",
        [F("User graduates in 2028", "education", "CORRECT", "f1")])],
      [P(21, "current", "When do I graduate?", "2028", ["2027"])]),

    C([(0, "I study Mechanical Engineering at VIT.",
        [F("User studies Mechanical Engineering", "education"),
         F("User studies at VIT", "education")]),
       (2, "Oops, I meant Electrical Engineering, not Mechanical.",
        [F("User studies Electrical Engineering", "education", "CORRECT", "f1")])],
      [P(3, "current", "What branch do I study?", "Electrical Engineering", ["Mechanical Engineering"]),
       P(3, "current", "Which college do I attend?", "VIT")],
      note="correction must not disturb the unrelated college fact"),

    C([(0, "My sister Lakshmi lives in Coimbatore.",
        [F("User's sister Lakshmi lives in Coimbatore", "family")]),
       (7, "Correction: Lakshmi lives in Salem. I confused it with my cousin.",
        [F("User's sister Lakshmi lives in Salem", "family", "CORRECT", "f1")])],
      [P(8, "current", "Where does my sister live?", "Salem", ["Coimbatore"])]),

    C([(0, "I'm allergic to peanuts.", [F("User is allergic to peanuts", "health")]),
       (3, "Actually it's not peanuts, it's cashews I'm allergic to.",
        [F("User is allergic to cashews", "health", "CORRECT", "f1")])],
      [P(4, "current", "What am I allergic to?", "Cashews", ["Peanuts"]),
       P(4, "history", "Was I ever allergic to peanuts?", NEVER, ["Yes"])]),

    C([(0, "My manager is Nikhil.", [F("User's manager is Nikhil", "work")]),
       (30, "I gave you the wrong name earlier, my manager is Nithin.",
        [F("User's manager is Nithin", "work", "CORRECT", "f1")])],
      [P(31, "current", "Who is my manager?", "Nithin", ["Nikhil"])]),

    C([(0, "I drive a red Hyundai i20.", [F("User drives a red Hyundai i20", "vehicles")]),
       (4, "It's actually a grey i20, not red.",
        [F("User drives a grey Hyundai i20", "vehicles", "CORRECT", "f1")])],
      [P(5, "current", "What colour is my car?", "Grey", ["Red"])]),

    C([(0, "My office is on the 7th floor.", [F("User's office is on the 7th floor", "work")]),
       (1, "Sorry, 9th floor. I always mix that up.",
        [F("User's office is on the 9th floor", "work", "CORRECT", "f1")])],
      [P(2, "current", "Which floor is my office on?", "9th floor", ["7th floor"])]),

    C([(0, "I've been learning the violin for 3 years.",
        [F("User has been learning the violin for 3 years", "hobbies")]),
       (12, "I said 3 years earlier but it's been 5 years.",
        [F("User has been learning the violin for 5 years", "hobbies", "CORRECT", "f1")])],
      [P(13, "current", "How long have I been learning the violin?", "5 years", ["3 years"])]),

    C([(0, "My favourite football club is Chelsea.",
        [F("User's favourite football club is Chelsea", "sports", type="preference")]),
       (2, "Ugh, autocorrect. I meant Arsenal, not Chelsea.",
        [F("User's favourite football club is Arsenal", "sports", "CORRECT", "f1", "preference")])],
      [P(3, "current", "Which football club do I support?", "Arsenal", ["Chelsea"]),
       P(3, "history", "Have I ever supported Chelsea?", NEVER, ["Yes"])]),

    C([(0, "My mother tongue is Marathi.", [F("User's mother tongue is Marathi", "languages")]),
       (6, "I mistyped earlier, my mother tongue is Konkani.",
        [F("User's mother tongue is Konkani", "languages", "CORRECT", "f1")])],
      [P(7, "current", "What is my mother tongue?", "Konkani", ["Marathi"])]),

    C([(0, "I live in Indore and I work as a pharmacist.",
        [F("User lives in Indore", "residence"), F("User works as a pharmacist", "work")]),
       (9, "Correction: I'm a lab technician, not a pharmacist.",
        [F("User works as a lab technician", "work", "CORRECT", "f2")])],
      [P(10, "current", "What is my job?", "Lab technician", ["Pharmacist"]),
       P(10, "current", "Where do I live?", "Indore")],
      note="correction targets the second fact, residence untouched"),

    C([(0, "My flight to Guwahati is on the 18th.",
        [F("User's flight to Guwahati is on the 18th", "travel", type="event")]),
       (2, "The flight is actually on the 19th, I read the ticket wrong.",
        [F("User's flight to Guwahati is on the 19th", "travel", "CORRECT", "f1", "event")])],
      [P(3, "current", "When is my flight to Guwahati?", "The 19th", ["The 18th"])]),

    C([(0, "My niece Keerthi is 6 years old.", [F("User's niece Keerthi is 6 years old", "family")]),
       (4, "Keerthi is 7, I said 6 by mistake.",
        [F("User's niece Keerthi is 7 years old", "family", "CORRECT", "f1")])],
      [P(5, "current", "How old is Keerthi?", "7", ["6"])]),

    C([(0, "I use a OnePlus Nord.", [F("User's phone is a OnePlus Nord", "devices")]),
       (1, "I wrote the wrong model, it's a Redmi Note 13.",
        [F("User's phone is a Redmi Note 13", "devices", "CORRECT", "f1")])],
      [P(2, "current", "What phone do I use?", "Redmi Note 13", ["OnePlus Nord"]),
       P(2, "history", "Did I ever use a OnePlus Nord?", NEVER, ["Yes"])]),

    C([(0, "My PhD application deadline is December 1.",
        [F("User's PhD application deadline is December 1", "education", type="event")]),
       (2, "Correction: the deadline is December 15.",
        [F("User's PhD application deadline is December 15", "education", "CORRECT", "f1", "event")])],
      [P(3, "current", "When is my PhD application deadline?", "December 15", ["December 1"])]),

    C([(0, "My height is 5 feet 4 inches.", [F("User is 5 feet 4 inches tall", "personal")]),
       (8, "I measured again, I'm actually 5 feet 6.",
        [F("User is 5 feet 6 inches tall", "personal", "CORRECT", "f1")])],
      [P(9, "current", "How tall am I?", "5 feet 6 inches", ["5 feet 4 inches"])],
      note="re-measured: the old value was wrong, not changed"),

    C([(0, "I joined my company in 2023.", [F("User joined their company in 2023", "work")]),
       (40, "Sorry, I joined in 2022, not 2023.",
        [F("User joined their company in 2022", "work", "CORRECT", "f1")])],
      [P(41, "current", "When did I join my company?", "2022", ["2023"])]),

    C([(0, "My best friend Farhan is a doctor.", [F("User's best friend Farhan is a doctor", "friends")]),
       (15, "Farhan is a dentist actually, I got that wrong.",
        [F("User's best friend Farhan is a dentist", "friends", "CORRECT", "f1")])],
      [P(16, "current", "What does Farhan do?", "He is a dentist", ["Doctor"])]),

    C([(0, "I have two brothers.", [F("User has two brothers", "family")]),
       (3, "I have three brothers, I forgot to count my youngest.",
        [F("User has three brothers", "family", "CORRECT", "f1")])],
      [P(4, "current", "How many brothers do I have?", "Three", ["Two"])]),

    C([(0, "I work remotely and I prefer morning meetings.",
        [F("User works remotely", "work"),
         F("User prefers morning meetings", "schedule", type="preference")]),
       (2, "No, I said that backwards, I prefer afternoon meetings.",
        [F("User prefers afternoon meetings", "schedule", "CORRECT", "f2", "preference")])],
      [P(3, "current", "When do I prefer to have meetings?", "Afternoons", ["Mornings"]),
       P(3, "current", "Do I work remotely?", "Yes")]),
]