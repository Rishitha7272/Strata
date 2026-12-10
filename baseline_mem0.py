import os
import tempfile
import uuid
from datetime import datetime

os.environ.setdefault("MEM0_TELEMETRY", "False")

from mem0 import Memory  # noqa: E402

import config  # noqa: E402


def _results(r):
    """Mem0 returns {'results': [...]} in newer versions, a plain list in older ones."""
    return r.get("results", []) if isinstance(r, dict) else (r or [])


class Mem0Memory:
    """Mem0 OSS with the SAME LLM (Groq) and embedder (MiniLM) as Recall.
    Fresh temp store per instance, so eval cases never share memories."""

    def __init__(self):
        os.environ.setdefault("GROQ_API_KEY", config.LLM_API_KEY or "")
        self.dir = tempfile.mkdtemp(prefix="mem0_")
        self.user = f"u_{uuid.uuid4().hex[:6]}"
        self.m = Memory.from_config({
            "llm": {"provider": "groq",
                    "config": {"model": config.LLM_MODEL, "temperature": 0.0, "max_tokens": 1000}},
            "embedder": {"provider": "huggingface",
                         "config": {"model": config.EMBED_MODEL}},
            "vector_store": {"provider": "chroma",
                             "config": {"collection_name": "mem0",
                                        "path": os.path.join(self.dir, "chroma")}},
            "history_db_path": os.path.join(self.dir, "history.db"),
        })

    def remember(self, message: str, now: datetime | None = None,
                 speakers: list[str] | None = None) -> list[dict]:
        r = self.m.add([{"role": "user", "content": message}], user_id=self.user)
        return [{"fact": x.get("memory", ""), "action": x.get("event", "ADD"),
                 "id": x.get("id"), "reason": "mem0"} for x in _results(r)]

    def recall(self, query: str, now: datetime | None = None, k: int = 5) -> list[dict]:
        r = self.m.search(query, user_id=self.user, limit=k)
        return [{"text": x.get("memory", ""), "score": x.get("score")} for x in _results(r)]

    def recall_text(self, query: str, now: datetime | None = None, k: int = 5) -> str:
        res = self.recall(query, now, k)
        return "\n".join(f"- {x['text']}" for x in res) or "(no relevant memories)"

    def maintain(self, now: datetime | None = None) -> list[dict]:
        return []  # Mem0 has no expiry / time-based maintenance

    def size(self) -> int:
        return len(_results(self.m.get_all(user_id=self.user)))


# ---------- smoke test ----------
if __name__ == "__main__":
    m = Mem0Memory()
    for msg in ["I live in Chennai. I love coffee. I have a dog named Buddy.",
                "I moved to Bangalore last month, quit coffee, got another dog, Scout."]:
        print(f"\n> {msg}")
        for x in m.remember(msg):
            print(f"  {x['action']:7} {x['fact']}")
    print("\nQ: Where do I live?\n" + m.recall_text("Where do I live?"))
    print("\nQ: Where did I live before?\n" + m.recall_text("Where did I live before?"))
    print(f"\nsize = {m.size()}")
    print("\nStep 11 smoke test OK")
    