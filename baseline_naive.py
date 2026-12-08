import uuid
from datetime import datetime

from extractor import extract
from vector_index import VectorIndex


class NaiveMemory:
    """Add-only vector store: same extractor, no update/archive/expiry, no dates."""

    def __init__(self, ephemeral: bool = True):
        self.v = VectorIndex(ephemeral=ephemeral)

    def remember(self, message: str, now: datetime | None = None,
                 speakers: list[str] | None = None) -> list[dict]:
        now = now or datetime.now()
        out = []
        for f in extract(message, [], now, speakers):
            mid = f"n_{uuid.uuid4().hex[:8]}"
            self.v.add(mid, f.text, f.subject)
            out.append({"fact": f.text, "action": "RETAIN", "id": mid, "reason": "naive: always add"})
        return out

    def recall(self, query: str, now: datetime | None = None, k: int = 5) -> list[dict]:
        return self.v.search(query, k=k)

    def recall_text(self, query: str, now: datetime | None = None, k: int = 5) -> str:
        res = self.recall(query, now, k)
        return "\n".join(f"- {r['text']}" for r in res) or "(no relevant memories)"

    def maintain(self, now: datetime | None = None) -> list[dict]:
        return []

    def size(self) -> int:
        return self.v.count()


# ---------- smoke test ----------
if __name__ == "__main__":
    import json
    from datetime import timedelta

    from answerer import answer
    from memory import Recall

    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)
    cases = {c["id"]: c for c in map(json.loads, open("eval/recall_stale.jsonl"))}

    for cid in [1, 32, 39]:
        c = cases[cid]
        print(f"\n=== Case {cid} ({c['kind']}): {c['question']}   gold: {c['gold']}")
        for name, mem in [("naive", NaiveMemory()), ("rules", Recall(ephemeral=True))]:
            for s in c["sessions"]:
                mem.remember(s["text"], now=day(s["day"]))
                mem.maintain(now=day(s["day"]))
            mem.maintain(now=day(c["ask_day"]))
            ctx = mem.recall_text(c["question"], now=day(c["ask_day"]))
            ans = answer(c["question"], ctx, day(c["ask_day"]))
            print(f"\n[{name}] size={mem.size()}\n{ctx}\n→ {ans}")

    print("\nStep 9c OK")