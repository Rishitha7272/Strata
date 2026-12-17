from authoring import C, F, P

CATEGORY = "supersession"
PREFIX = "sup"

CASES = [
    C([(0, "I live in Guntur.", [F("User lives in Guntur", "residence")]),
       (200, "Moved to Vijayawada two months ago.",
        [F("User lives in Vijayawada", "residence", "SUPERSEDE", "f1", offset=60)])],
      [P(201, "current", "Where do I live?", "Vijayawada", ["Guntur"])]),

    C([(0, "I work at HCL.", [F("User works at HCL", "work")]),
       (150, "I've joined Mindtree as a senior analyst.",
        [F("User works at Mindtree as a senior analyst", "work", "SUPERSEDE", "f1")])],
      [P(151, "current", "Where do I work?", "Mindtree", ["HCL"])]),

    C([(0, "My phone is a Moto G84.", [F("User's phone is a Moto G84", "devices")]),
       (90, "Got a Nothing Phone 2 last week and gave the Moto to my mom.",
        [F("User's phone is a Nothing Phone 2", "devices", "SUPERSEDE", "f1", offset=7)])],
      [P(91, "current", "What phone do I use?", "Nothing Phone 2", ["Moto G84"])]),

    C([(0, "I'm an intern at Ola.", [F("User is an intern at Ola", "work")]),
       (120, "They converted me to a full-time associate.",
        [F("User is a full-time associate at Ola", "work", "SUPERSEDE", "f1")])],
      [P(121, "current", "What is my role at Ola?", "Full-time associate", ["Intern"])]),

    C([(0, "My team lead is Harini.", [F("User's team lead is Harini", "work")]),
       (60, "Harini moved teams; Ashwin is my lead now.",
        [F("User's team lead is Ashwin", "work", "SUPERSEDE", "f1")])],
      [P(61, "current", "Who is my team lead?", "Ashwin", ["Harini"])]),

    C([(0, "I'm learning Kathak.", [F("User is learning Kathak", "hobbies")]),
       (100, "Stopped Kathak, I do Bharatanatyam now.",
        [F("User is learning Bharatanatyam", "hobbies", "SUPERSEDE", "f1")])],
      [P(101, "current", "Which dance form am I learning?", "Bharatanatyam", ["Kathak"])]),

    C([(0, "I drive a Tata Tiago.", [F("User drives a Tata Tiago", "vehicles")]),
       (300, "Traded in the Tiago for a Honda Elevate.",
        [F("User drives a Honda Elevate", "vehicles", "SUPERSEDE", "f1")])],
      [P(301, "current", "What car do I drive?", "Honda Elevate", ["Tata Tiago"])]),

    C([(0, "My rent is 15,000 a month.", [F("User's rent is 15,000 a month", "residence")]),
       (180, "My landlord raised the rent to 17,500.",
        [F("User's rent is 17,500 a month", "residence", "SUPERSEDE", "f1")])],
      [P(181, "current", "How much is my rent?", "17,500 a month", ["15,000"])]),

    C([(0, "I use Notion for notes.", [F("User uses Notion for notes", "tools", type="preference")]),
       (50, "Switched to Obsidian for notes; Notion got too slow.",
        [F("User uses Obsidian for notes", "tools", "SUPERSEDE", "f1", "preference")])],
      [P(51, "current", "Which app do I use for notes?", "Obsidian", ["Notion"])]),

    C([(0, "I'm in the 6th semester.", [F("User is in the 6th semester", "education")]),
       (180, "The 7th semester started this week.",
        [F("User is in the 7th semester", "education", "SUPERSEDE", "f1")])],
      [P(181, "current", "Which semester am I in?", "7th", ["6th"])]),

    C([(0, "I'm dating someone named Varun.", [F("User is dating Varun", "relationship")]),
       (200, "Varun and I broke up.",
        [F("User is no longer dating Varun", "relationship", "SUPERSEDE", "f1")])],
      [P(201, "current", "Am I dating Varun?", "No", ["Yes"])],
      note="change stated as a negation"),

    C([(0, "I live with my parents.", [F("User lives with their parents", "residence")]),
       (90, "Moved into a PG near my office.",
        [F("User lives in a PG near the office", "residence", "SUPERSEDE", "f1")])],
      [P(91, "current", "Where do I live?", "In a PG near the office", ["With my parents"])]),

    C([(0, "My favourite show is Panchayat.", [F("User's favourite show is Panchayat", "tv", type="preference")]),
       (60, "Now I'm obsessed with Kota Factory, it's my favourite.",
        [F("User's favourite show is Kota Factory", "tv", "SUPERSEDE", "f1", "preference")])],
      [P(61, "current", "What is my favourite show?", "Kota Factory", ["Panchayat"])]),

    C([(0, "I bank with SBI.", [F("User banks with SBI", "finance")]),
       (100, "Moved all my accounts to HDFC.",
        [F("User banks with HDFC", "finance", "SUPERSEDE", "f1")])],
      [P(101, "current", "Which bank do I use?", "HDFC", ["SBI"])]),

    C([(0, "I commute by metro.", [F("User commutes by metro", "commute", type="preference")]),
       (45, "I've started cycling to work instead of taking the metro.",
        [F("User cycles to work", "commute", "SUPERSEDE", "f1", "preference")])],
      [P(46, "current", "How do I get to work?", "By cycling", ["Metro"])]),

    C([(0, "My password manager is LastPass.", [F("User's password manager is LastPass", "tools")]),
       (30, "Migrated to Bitwarden.",
        [F("User's password manager is Bitwarden", "tools", "SUPERSEDE", "f1")])],
      [P(31, "current", "Which password manager do I use?", "Bitwarden", ["LastPass"])],
      note="very short message, no 'now'"),

    C([(0, "I'm a junior developer.", [F("User is a junior developer", "work")]),
       (365, "Got promoted to Software Engineer II!",
        [F("User is a Software Engineer II", "work", "SUPERSEDE", "f1")])],
      [P(366, "current", "What is my title?", "Software Engineer II", ["Junior developer"])]),

    C([(0, "My desk is on the 2nd floor.", [F("User's desk is on the 2nd floor", "work")]),
       (60, "We moved to the 4th floor.", [F("User's desk is on the 4th floor", "work", "SUPERSEDE", "f1")]),
       (150, "Another reshuffle, now I sit on the 6th floor.",
        [F("User's desk is on the 6th floor", "work", "SUPERSEDE", "f2")])],
      [P(151, "current", "Which floor is my desk on?", "6th", ["2nd", "4th"])],
      note="three-step chain"),

    C([(0, "I live in Jalandhar and I work at a bank.",
        [F("User lives in Jalandhar", "residence"), F("User works at a bank", "work")]),
       (120, "I moved to Amritsar, but I'm still at the same bank.",
        [F("User lives in Amritsar", "residence", "SUPERSEDE", "f1"),
         F("User still works at the bank", "work", "NOOP", "f2")])],
      [P(121, "current", "Where do I live?", "Amritsar", ["Jalandhar"]),
       P(121, "current", "Where do I work?", "At a bank")],
      note="one fact changes, the other is restated"),

    C([(0, "My coach is Mr. Pillai.", [F("User's coach is Mr. Pillai", "sports")]),
       (40, "Mr. Rao trains our batch these days.",
        [F("User's coach is Mr. Rao", "sports", "SUPERSEDE", "f1")])],
      [P(41, "current", "Who is my coach?", "Mr. Rao", ["Mr. Pillai"])],
      note="implicit replacement"),

    C([(0, "My reading goal is 20 books this year.", [F("User's reading goal is 20 books this year", "goals")]),
       (150, "Already read 20, so I'm raising my goal to 30.",
        [F("User has read 20 books this year", "achievements", type="event"),
         F("User's reading goal is 30 books this year", "goals", "SUPERSEDE", "f1")])],
      [P(151, "current", "What is my reading goal?", "30 books", ["20 books"])]),

    C([(0, "I wake up at 8 am.", [F("User wakes up at 8 am", "schedule", type="preference")]),
       (20, "New job, so I'm up at 6 now.",
        [F("User started a new job", "work", type="event"),
         F("User wakes up at 6 am", "schedule", "SUPERSEDE", "f1", "preference")])],
      [P(21, "current", "What time do I wake up?", "6 am", ["8 am"])]),

    C([(0, "My email is on Yahoo.", [F("User's email provider is Yahoo", "accounts")]),
       (70, "I only use Gmail now; I deleted my Yahoo account.",
        [F("User's email provider is Gmail", "accounts", "SUPERSEDE", "f1")])],
      [P(71, "current", "Which email provider do I use?", "Gmail", ["Yahoo"])]),

    C([(0, "My dog Simba lives with me.", [F("User's dog Simba lives with user", "pets")]),
       (200, "Simba lives with my parents now; my new flat doesn't allow pets.",
        [F("User's dog Simba lives with user's parents", "pets", "SUPERSEDE", "f1")])],
      [P(201, "current", "Where does Simba live?", "With my parents", ["With me"])]),

    C([(0, "I'm the treasurer of the photography club.",
        [F("User is treasurer of the photography club", "hobbies")]),
       (180, "I became the club president this term.",
        [F("User is president of the photography club", "hobbies", "SUPERSEDE", "f1")])],
      [P(181, "current", "What is my role in the photography club?", "President", ["Treasurer"])]),
]