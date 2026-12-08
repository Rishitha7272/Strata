from datetime import datetime

from llm import chat

SYSTEM = """Answer the question using ONLY the memories below.
Today is {today}.
Lines marked [current] are true now. Lines marked [archived] were true in the past (dates shown).
If the memories don't contain the answer, say "I don't know".
Answer in one short sentence."""


def answer(question: str, memories: str, now: datetime, model: str | None = None) -> str:
    return chat(
        [{"role": "system", "content": SYSTEM.replace("{today}", now.date().isoformat())},
         {"role": "user", "content": f"Memories:\n{memories}\n\nQuestion: {question}"}],
        model=model, max_tokens=500,
    ).strip()