import math
import re
from datetime import datetime

from store import parse

TEMPORAL = re.compile(
    r"\b(before|used? to|previous(ly)?|earlier|formerly|originally|last year|"
    r"history|in the past|anymore|(19|20)\d{2})\b",
    re.I,
)


def is_temporal(query: str) -> bool:
    return bool(TEMPORAL.search(query))


def retrieve(query: str, store, index, now: datetime, k: int = 5,
             temporal: bool = True, filter_expired: bool = True) -> list[dict]:
    statuses = ("active", "archived") if temporal and is_temporal(query) else ("active",)

    hits = {h["id"]: h["similarity"] for h in index.search(query, k=k * 2, statuses=statuses)}
    rows = store.get_many(list(hits))

    results = []
    for m in rows:
        exp = parse(m["expires_at"])
        if filter_expired and exp and exp < now:
            continue
        age = max(0, (now - parse(m["valid_from"])).days)
        recency = math.exp(-age / 365)
        sim = hits[m["id"]]
        score = 0.8 * sim + 0.1 * recency + 0.1 * m["confidence"]
        results.append({**m, "similarity": sim, "score": round(score, 4)})

    results.sort(key=lambda r: -r["score"])
    results = results[:k]

    store.bump_access([r["id"] for r in results], now)
    return results

def format_memories(results: list[dict]) -> str:
    lines = []
    for r in results:
        start = r["valid_from"][:10]
        if r["status"] == "active":
            until = f", until {r['expires_at'][:10]}" if r.get("expires_at") else ""
            lines.append(f"[current] {r['text']} (since {start}{until})")
        else:
            lines.append(f"[archived] {r['text']} ({start} → {(r['valid_to'] or '?')[:10]})")
    return "\n".join(lines) if lines else "(no relevant memories)"

# ---------- smoke test ----------
if __name__ == "__main__":
    from datetime import timedelta

    from memory import Recall

    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)

    r = Recall(ephemeral=True)
    for d, msg in [(0, "I live in Chennai. I love coffee. I have a dog named Buddy."),
                   (240, "I moved to Bangalore last month, quit coffee, got another dog, "
                         "Scout. Busy with exams this week.")]:
        print(f"\nDay {d}: {msg}")
        for x in r.remember(msg, now=day(d)):
            print(f"  {x['action']:8} {x['fact']}   ({x['reason']})")

    def ask(q, n):
        res = r.recall(q, now=day(n))
        print(f"\nQ (Day {n}): {q}   temporal={is_temporal(q)}")
        print(format_memories(res))
        return res

    q1 = ask("Where do I live?", 241)
    assert q1[0]["text"] == "User lives in Bangalore"
    assert all("Chennai" not in x["text"] for x in q1)

    q2 = ask("Where did I live before?", 241)
    assert any("Chennai" in x["text"] and x["status"] == "archived" for x in q2)

    q3 = ask("Do I drink coffee?", 241)
    assert "not" in q3[0]["text"].lower()

    q4 = ask("Am I busy?", 250)       # exam fact expired on Day 247
    assert all("exam" not in x["text"].lower() for x in q4)

    print("\nStep 7 OK")