import json
import re
from datetime import datetime, timedelta
from typing import Literal

import openai
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

import config
from llm import chat_json

SYSTEM = """You extract facts about the USER from one message, for a long-term memory system.
Return JSON: {"facts": [ {...}, ... ]}

Each fact:
- text: one atomic fact, third person, starting with "User" (e.g. "User lives in Chennai").
- subject: a BROAD snake_case category, never the specific value.
    Prefer: residence, work, education, family, friends, pets, food, drink, music, hobbies,
            health, schedule, travel, achievements, goals, finance.
    REUSE an existing subject whenever it fits. Invent a new one only if none fits.
- type:
    stable      = long-lasting facts (home, job, family, pets, education)
    preference  = likes, dislikes, habits, diet
    temporary   = true only for a short while ("busy this week", "travelling tomorrow")
    event       = one-off happening ("won a hackathon", "had a job interview")
- confidence: 0-1, how clearly the user stated it ("I think maybe" -> lower).
- expires_in_days: ONLY for temporary facts, days until it stops being true. Otherwise null.
- valid_from_offset_days: how many days ago it became true. 0 if now or unknown ("last month" -> 30).
- replaces_previous: true if this fact makes an older fact on the same subject no longer true
  (moved house, quit something, changed job, sold a pet). false if it ADDS to it
  (another pet, a new hobby, another friend). false if there is no older fact.

Rules:
- Only facts about the user and their life. Ignore questions, greetings, small talk, general world facts.
- Write a change as the NEW state: "moved to X" -> "User lives in X"; "quit coffee" -> "User does not drink coffee".
- Split compound sentences into separate facts.
- A temporary fact must NEVER use the subject of a stable fact. Trips -> travel, busy/free/deadlines -> schedule.
  "Flying to Delhi tomorrow" is travel, not residence.
- If the user stops, quits, or no longer does/has something, that fact ALWAYS has replaces_previous: true
  ("User does not play badminton", "User is no longer close friends with Kavya").
- Anything limited to a time window (today, tomorrow, this week, till Sunday) is temporary, even if it
  is also an event. "In Mumbai this week for a hackathon" -> temporary, subject travel.
  - A time phrase applies to every fact it covers: "moved to X and joined Y last month" -> both get 30.
- Nothing worth remembering -> {"facts": []}"""

SPEAKERS_ADDON = """

OVERRIDE for this message: it is a conversation between {names}.
Extract facts about BOTH people. Start each fact with the person's name instead of "User"
(e.g. "Caroline lives in Boston"). Prefix every subject with the person's lowercase first name
(e.g. caroline_residence, melanie_family) so the two people's facts never mix."""


class Fact(BaseModel):
    text: str = Field(min_length=3)
    subject: str
    type: Literal["stable", "preference", "temporary", "event"]
    confidence: float = Field(ge=0, le=1)
    expires_in_days: int | None = None
    valid_from_offset_days: int = Field(default=0, ge=0)
    replaces_previous: bool = False
    source: str = ""          # original message; set by extract(), not by the LLM

    @field_validator("subject")
    @classmethod
    def snake(cls, v: str) -> str:
        v = re.sub(r"[^a-z0-9]+", "_", v.strip().lower()).strip("_")
        if not v:
            raise ValueError("empty subject")
        return v

    @model_validator(mode="after")
    def temp_needs_expiry(self):
        if self.type == "temporary" and not self.expires_in_days:
            self.expires_in_days = config.TEMP_FACT_TTL_DAYS
        if self.type != "temporary":
            self.expires_in_days = None
        return self

    # helpers used by the executor
    def valid_from(self, now: datetime) -> datetime:
        return now - timedelta(days=self.valid_from_offset_days)

    def expires_at(self, now: datetime) -> datetime | None:
        return now + timedelta(days=self.expires_in_days) if self.expires_in_days else None


class FactList(BaseModel):
    facts: list[Fact]


def extract(message: str, existing_subjects: list[str], now: datetime,
            speakers: list[str] | None = None) -> list[Fact]:
    system = SYSTEM
    if speakers:
        system += SPEAKERS_ADDON.replace("{names}", " and ".join(speakers))
    user = (
        f"Existing subjects: {json.dumps(sorted(existing_subjects))}\n"
        f"Today: {now.date().isoformat()}\n"
        f"Message: {message}"
    )
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]

    for _ in range(2):  # try, retry once, then skip
        try:
            facts = FactList.model_validate(chat_json(msgs)).facts
            for f in facts:
                f.source = message
            return facts
        except (json.JSONDecodeError, ValidationError, openai.BadRequestError):
            continue
    return []


# ---------- smoke test ----------
if __name__ == "__main__":
    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)

    def show(msg, facts):
        print(f"\n> {msg}")
        for f in facts:
            extra = f" exp={f.expires_in_days}d" if f.expires_in_days else ""
            extra += f" from=-{f.valid_from_offset_days}d" if f.valid_from_offset_days else ""
            extra += " REPLACES" if f.replaces_previous else ""
            print(f"  [{f.type:10}] {f.subject:15} {f.confidence:.2f}  {f.text}{extra}")

    # Day 0
    m0 = "I live in Chennai. I love coffee. I have a dog named Buddy."
    f0 = extract(m0, [], day(0))
    show(m0, f0)
    assert len(f0) == 3

    # Day 240, with existing subjects passed in
    subjects = [f.subject for f in f0]
    m1 = "I moved to Bangalore last month, quit coffee, got another dog, Scout. Busy with exams this week."
    f1 = extract(m1, subjects, day(240))
    show(m1, f1)
    res = [f for f in f1 if "Bangalore" in f.text]
    assert res and res[0].subject == next(f.subject for f in f0 if "Chennai" in f.text), "subject not reused"
    assert any(f.type == "temporary" and f.expires_in_days for f in f1)
    assert all(f.source == m1 for f in f1)

    # Nothing to remember
    m2 = "What's the capital of France?"
    f2 = extract(m2, subjects, day(241))
    show(m2, f2)
    assert f2 == []

    # Eyeball the rest
    others = [
        "I think I might be getting into jazz lately.",
        "My sister Priya just got married!",
        "I'm vegetarian, so no meat suggestions please.",
        "I work as a data analyst at Infosys.",
        "Flying to Delhi tomorrow for a conference, back Sunday.",
        "Won first place at the college hackathon yesterday.",
        "hey, thanks for the help earlier",
    ]
    for m in others:
        show(m, extract(m, subjects, day(241)))

    trip = extract("Flying to Delhi tomorrow for a conference, back Sunday.", ["residence", "pets"], day(241))
    show("(trip check)", trip)
    assert all(f.subject != "residence" for f in trip), "trip leaked into residence"

    print("\nStep 3 OK (check the printed facts look right)")