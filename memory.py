from datetime import datetime

import config
from contradiction import find_candidates
from executor import Decision, Executor
from extractor import extract
from features import build_all
from retriever import format_memories, retrieve
from store import Store
from vector_index import VectorIndex


class Recall:
    def __init__(self, policy: str = "rules", ephemeral: bool = False):
        self.s = Store(":memory:" if ephemeral else config.DB_PATH)
        self.v = VectorIndex(ephemeral=ephemeral)
        self.ex = Executor(self.s, self.v)
        self.policy = policy
        if policy == "rules":
            from policy_rules import decide
        elif policy == "llm":
            from policy_llm import decide
        elif policy == "learned":
            from policy_learned import decide          
        else:
            raise ValueError(policy)
        self._decide = decide

    def remember(self, message: str, now: datetime | None = None,
                 speakers: list[str] | None = None) -> list[dict]:
        now = now or datetime.now()
        out = []
        for f in extract(message, self.s.subjects(), now, speakers):
            cands = find_candidates(f, self.s, self.v)
            d = self._decide(f, cands, build_all(f, cands, self.s, now))
            mid = self.ex.apply(d, now, f)
            out.append({"fact": f.text, "action": d.action, "id": mid, "reason": d.reason})
        return out

    def recall(self, query: str, now: datetime | None = None, k: int = 5) -> list[dict]:
        return retrieve(query, self.s, self.v, now or datetime.now(), k=k)

    def recall_text(self, query: str, now: datetime | None = None, k: int = 5) -> str:
        return format_memories(self.recall(query, now, k))

    def forget(self, query: str, now: datetime | None = None) -> str | None:
        now = now or datetime.now()
        hits = self.v.search(query, k=1)
        if not hits:
            return None
        self.ex.apply(Decision("FORGET", target_id=hits[0]["id"], reason="user request"), now)
        return hits[0]["text"]

    def history(self, subject: str) -> list[dict]:
        return self.s.history(subject)

    def maintain(self, now: datetime | None = None) -> list[dict]:
        from maintenance import run
        return run(self.s, self.ex, now or datetime.now())
    
    def size(self) -> int:
        return self.s.count_active()