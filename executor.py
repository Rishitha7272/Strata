from dataclasses import dataclass, field
from datetime import datetime

from llm import chat_json
from store import parse


@dataclass
class Decision:
    action: str                     # RETAIN | NOOP | UPDATE | ARCHIVE | CONSOLIDATE | FORGET
    target_id: str | None = None
    target_ids: list[str] = field(default_factory=list)   # CONSOLIDATE only
    merged_text: str | None = None
    reason: str = ""
    policy: str = "rules"


MERGE_SYSTEM = """These facts about the user are ALL true at the same time.
Combine them into ONE concise fact starting with "User".
Never drop any name, number or detail from any fact.
Example: "User has a dog named Buddy" + "User has a dog named Scout"
      -> "User has two dogs, Buddy and Scout"
Return JSON: {"text": "..."}"""


def merge_texts(texts: list[str]) -> str:
    listing = "\n".join(f"{i+1}. {t}" for i, t in enumerate(texts))
    r = chat_json([{"role": "system", "content": MERGE_SYSTEM},
                   {"role": "user", "content": listing}])
    return r["text"].strip()


class Executor:
    """Writes SQLite first, then Chroma. Any failure → SQLite rollback + Chroma undo."""

    def __init__(self, store, index, hard_delete: bool = False):
        self.s, self.v = store, index
        self.hard_delete = hard_delete   # ablation: delete old facts instead of archiving

    def apply(self, d: Decision, now: datetime, fact=None) -> str | None:
        undo = []
        try:
            with self.s.transaction():
                return getattr(self, f"_{d.action.lower()}")(d, now, fact, undo)
        except Exception:
            for fn in reversed(undo):
                try:
                    fn()
                except Exception:
                    pass
            raise

    # ---------- actions ----------
    def _retain(self, d, now, fact, undo):
        mid = self.s.insert(fact.text, fact.subject, fact.type, fact.confidence, now,
                            valid_from=fact.valid_from(now), expires_at=fact.expires_at(now))
        self.s.log("RETAIN", mid, now, reason=d.reason or "new fact",
                   new_text=fact.text, policy=d.policy)
        self.v.add(mid, fact.text, fact.subject)
        undo.append(lambda: self.v.delete(mid))
        return mid

    def _noop(self, d, now, fact, undo):
        self.s.bump_access([d.target_id], now)
        self.s.log("NOOP", d.target_id, now, reason=d.reason,
                   new_text=fact.text if fact else None, policy=d.policy)
        return d.target_id

    def _update(self, d, now, fact, undo):
        old = self.s.get(d.target_id)
        merged = d.merged_text or merge_texts([old["text"], fact.text])
        self.s.update_text(d.target_id, merged, now,
                           confidence=max(old["confidence"], fact.confidence))
        self.s.log("UPDATE", d.target_id, now, reason=d.reason,
                   old_text=old["text"], new_text=merged, policy=d.policy)
        self.v.update_text(d.target_id, merged)
        undo.append(lambda: self.v.update_text(d.target_id, old["text"]))
        return d.target_id

    def _archive(self, d, now, fact, undo):
        old = self.s.get(d.target_id)
        if self.hard_delete:
            self.s.delete(d.target_id)
            self.s.log("DELETE", d.target_id, now, reason=d.reason + " (ablation: hard delete)",
                       old_text=old["text"], policy=d.policy)
            self.v.delete(d.target_id)
            undo.append(lambda: self.v.add(old["id"], old["text"], old["subject"], old["status"]))
        else:
            self.s.archive(d.target_id, now, valid_to=fact.valid_from(now))
            self.s.log("ARCHIVE", d.target_id, now, reason=d.reason,
                       old_text=old["text"], policy=d.policy)
            self.v.set_status(d.target_id, "archived")
            undo.append(lambda: self.v.set_status(d.target_id, "active"))
        return self._retain(Decision("RETAIN", reason=f"replaces {d.target_id}", policy=d.policy),
                            now, fact, undo)

    def _consolidate(self, d, now, fact, undo):
        olds = self.s.get_many(d.target_ids)
        types = [o["type"] for o in olds]
        mid = self.s.insert(
            d.merged_text, olds[0]["subject"], max(set(types), key=types.count),
            min(o["confidence"] for o in olds), now,
            valid_from=min(parse(o["valid_from"]) for o in olds),
        )
        self.v.add(mid, d.merged_text, olds[0]["subject"])
        undo.append(lambda: self.v.delete(mid))
        for o in olds:
            self.s.archive(o["id"], now, merged_into=mid)
            self.v.set_status(o["id"], "archived")
            undo.append(lambda i=o["id"]: self.v.set_status(i, "active"))
        self.s.log("CONSOLIDATE", mid, now, reason=d.reason,
                   old_text=" | ".join(o["text"] for o in olds),
                   new_text=d.merged_text, policy=d.policy)
        return mid

    def _forget(self, d, now, fact, undo):
        old = self.s.get(d.target_id)
        if not old:
            return None
        self.s.delete(d.target_id)
        self.s.log("FORGET", d.target_id, now, reason=d.reason,
                   old_text=old["text"], policy=d.policy)
        self.v.delete(d.target_id)
        undo.append(lambda: self.v.add(old["id"], old["text"], old["subject"], old["status"]))
        return None