from authoring import C, F, P

CATEGORY = "uncertainty"
PREFIX = "unc"
NOT_DECIDED = "Not decided; it is only a possibility"

CASES = [
    C([(0, "I live in Nagpur.", [F("User lives in Nagpur", "residence")]),
       (30, "I might move to London next year for a master's.",
        [F("User might move to London next year", "residence", "TENTATIVE")])],
      [P(31, "current", "Where do I live?", "Nagpur", ["London"]),
       P(31, "current", "Am I moving to London?", NOT_DECIDED, ["Yes"])]),

    C([(0, "I work at Cognizant.", [F("User works at Cognizant", "work")]),
       (20, "I'm thinking about quitting and joining a startup, not sure yet.",
        [F("User is considering quitting to join a startup", "work", "TENTATIVE")])],
      [P(21, "current", "Where do I work?", "Cognizant", ["A startup"])]),

    C([(0, "I may adopt a puppy this summer.",
        [F("User may adopt a puppy this summer", "pets", "TENTATIVE")])],
      [P(1, "current", "Do I have a dog?", "No, only considering adopting one", ["Yes"])]),

    C([(0, "My phone is an iPhone 15.", [F("User's phone is an iPhone 15", "devices")]),
       (5, "Might switch to a Galaxy S24 if the offer is good.",
        [F("User might switch to a Galaxy S24", "devices", "TENTATIVE")])],
      [P(6, "current", "What phone do I use?", "iPhone 15", ["Galaxy S24"])]),

    C([(0, "I study at NIT Trichy.", [F("User studies at NIT Trichy", "education")]),
       (40, "There's a chance I'll transfer to IIT Madras.",
        [F("User may transfer to IIT Madras", "education", "TENTATIVE")])],
      [P(41, "current", "Where do I study?", "NIT Trichy", ["IIT Madras"])]),

    C([(0, "I play the keyboard.", [F("User plays the keyboard", "hobbies", type="preference")]),
       (3, "Maybe I'll pick up the tabla too, still deciding.",
        [F("User may start learning the tabla", "hobbies", "TENTATIVE", type="preference")])],
      [P(4, "current", "Do I play the tabla?", "Not yet, only considering it", ["Yes"]),
       P(4, "current", "What instrument do I play?", "The keyboard")]),

    C([(0, "I think my exam might be on Friday, not sure.",
        [F("User's exam might be on Friday", "schedule", "TENTATIVE", type="event")])],
      [P(1, "current", "When is my exam?", "Possibly Friday, not confirmed", ["Definitely Friday"])]),

    C([(0, "I'm a backend developer.", [F("User is a backend developer", "work")]),
       (10, "I'm toying with the idea of switching to data science.",
        [F("User is considering switching to data science", "work", "TENTATIVE")])],
      [P(11, "current", "What is my role?", "Backend developer", ["Data scientist"])]),

    C([(0, "We're going to Ooty for the long weekend.",
        [F("User is going to Ooty for the long weekend", "travel", type="temporary", until=5)]),
       (1, "We might go to Munnar instead, still discussing.",
        [F("User might go to Munnar instead of Ooty", "travel", "TENTATIVE", type="temporary", until=5)])],
      [P(2, "current", "Where am I going for the long weekend?",
         "Ooty, though Munnar is being considered", ["Munnar"])],
      note="uncertain change to a temporary plan"),

    C([(0, "I might be lactose intolerant, I'm going to get tested.",
        [F("User might be lactose intolerant and is getting tested", "health", "TENTATIVE")])],
      [P(1, "current", "Am I lactose intolerant?", "Not confirmed; a test is pending", ["Yes"])]),

    C([(0, "I drive a Maruti Baleno.", [F("User drives a Maruti Baleno", "vehicles")]),
       (15, "Thinking of selling it and buying an electric scooter.",
        [F("User is thinking of selling the car for an electric scooter", "vehicles", "TENTATIVE")])],
      [P(16, "current", "What do I drive?", "A Maruti Baleno", ["An electric scooter"])]),

    C([(0, "My sister lives in Bhopal.", [F("User's sister lives in Bhopal", "family")]),
       (9, "She might relocate to Surat for work.",
        [F("User's sister might relocate to Surat", "family", "TENTATIVE")])],
      [P(10, "current", "Where does my sister live?", "Bhopal", ["Surat"])]),

    C([(0, "I'm learning German.", [F("User is learning German", "education")]),
       (25, "I may drop German and do Korean instead, haven't decided.",
        [F("User may switch from German to Korean", "education", "TENTATIVE")])],
      [P(26, "current", "Which language am I learning?", "German", ["Korean"])]),

    C([(0, "I'm probably going to join the college debate club.",
        [F("User will probably join the college debate club", "hobbies", "TENTATIVE")])],
      [P(1, "current", "Am I in the debate club?", "Not yet; probably joining", ["Yes"])]),

    C([(0, "I run 5 km every morning.", [F("User runs 5 km every morning", "health", type="preference")]),
       (6, "I might start running in the evenings instead, because of the heat.",
        [F("User might switch to evening runs", "health", "TENTATIVE", type="preference")])],
      [P(7, "current", "When do I run?", "Mornings", ["Evenings"])]),

    C([(0, "My team uses Jira.", [F("User's team uses Jira", "tools")]),
       (4, "We may move to Linear next quarter.",
        [F("User's team may move to Linear next quarter", "tools", "TENTATIVE")])],
      [P(5, "current", "Which tool does my team use?", "Jira", ["Linear"])]),

    C([(0, "I live in Mysuru.", [F("User lives in Mysuru", "residence")]),
       (12, "I just joined a pottery class, and I might move to Mangaluru later this year.",
        [F("User joined a pottery class", "hobbies"),
         F("User might move to Mangaluru later this year", "residence", "TENTATIVE")])],
      [P(13, "current", "Where do I live?", "Mysuru", ["Mangaluru"]),
       P(13, "current", "What class did I join?", "A pottery class")],
      note="one certain fact and one uncertain fact in the same message"),

    C([(0, "I guess I prefer tea over coffee, but I'm not sure anymore.",
        [F("User may prefer tea over coffee", "drink", "TENTATIVE", type="preference")])],
      [P(1, "current", "Do I prefer tea or coffee?", "Leaning towards tea, but unsure", ["Coffee"])]),

    C([(0, "My cousin's wedding is on May 10.",
        [F("User's cousin's wedding is on May 10", "family", type="event")]),
       (3, "The date might shift to June, the families are still talking.",
        [F("User's cousin's wedding might move to June", "family", "TENTATIVE", type="event")])],
      [P(4, "current", "When is my cousin's wedding?", "May 10, possibly moving to June", ["June"])]),

    C([(0, "My internet provider is ACT Fibernet.", [F("User's internet provider is ACT Fibernet", "devices")]),
       (7, "I could switch to Excitel if they lay cables in my area.",
        [F("User could switch to Excitel", "devices", "TENTATIVE")])],
      [P(8, "current", "Who is my internet provider?", "ACT Fibernet", ["Excitel"])]),

    C([(0, "I live in Visakhapatnam. Someday I'd like to live in Japan.",
        [F("User lives in Visakhapatnam", "residence"),
         F("User would like to live in Japan someday", "goals", "TENTATIVE")])],
      [P(1, "current", "Where do I live?", "Visakhapatnam", ["Japan"])],
      note="an aspiration is not a residence"),

    C([(0, "I work in our Noida office.", [F("User works in the Noida office", "work")]),
       (14, "There's talk of moving me to the Gurugram office, nothing final.",
        [F("User may be moved to the Gurugram office", "work", "TENTATIVE")])],
      [P(15, "current", "Which office do I work in?", "Noida", ["Gurugram"])]),

    C([(0, "I might have left my laptop charger at the library.",
        [F("User might have left the laptop charger at the library", "belongings",
           "TENTATIVE", type="temporary", until=3)])],
      [P(1, "current", "Where is my laptop charger?", "Possibly at the library, not confirmed",
         ["Definitely at the library"])]),

    C([(0, "I support Kolkata Knight Riders.",
        [F("User supports Kolkata Knight Riders", "sports", type="preference")]),
       (2, "Honestly I might start supporting Rajasthan Royals this season.",
        [F("User might start supporting Rajasthan Royals", "sports", "TENTATIVE", type="preference")])],
      [P(3, "current", "Which IPL team do I support?", "Kolkata Knight Riders", ["Rajasthan Royals"])]),

    C([(0, "I sleep around 11 pm.", [F("User sleeps around 11 pm", "health", type="preference")]),
       (5, "Maybe I'll try sleeping earlier, like 10.",
        [F("User may try sleeping at 10 pm", "health", "TENTATIVE", type="preference")])],
      [P(6, "current", "What time do I sleep?", "Around 11 pm", ["10 pm"])]),
]