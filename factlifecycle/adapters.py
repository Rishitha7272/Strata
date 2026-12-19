import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from baseline_naive import NaiveMemory  # noqa: E402
from contradiction import find_candidates  # noqa: E402
from extractor import Fact  # noqa: E402
from features import build_all  # noqa: E402
from memory import Recall  # noqa: E402
from policy_learned import REPLACE_CUE  # noqa: E402

BASE = datetime(2026, 1, 1)
MAP = {"RETAIN": "ADD", "UPDATE": "MERGE", "ARCHIVE": "SUPERSEDE", "NOOP": "NOOP"}


def at(day: int) -> datetime:
    return BASE + timedelta(days=day)


def to_fact(g: dict, text: str, day: int) -> Fact:
    exp = None
    if g.get("until_day") is not None:
        exp = max(1, g["until_day"] - day)
    f = Fact(text=g["text"], subject=g["subject"], type=g.get("type", "stable"), confidence=0.95,
             expires_in_days=exp, valid_from_offset_days=g.get("offset_days", 0))
    f.replaces_previous = bool(REPLACE_CUE.search(text))
    f.source = text
    return f


class RecallAdapter:
    def __init__(self, policy: str):
        self.policy = policy
        self.reset()

    def reset(self):
        self.mem = Recall(policy=self.policy, ephemeral=True)
        self.fid_of = {}                      # memory id -> gold fact id that created it

    def ingest(self, text, day):
        return self.mem.remember(text, now=at(day))

    def ingest_facts(self, facts, text, day):
        out, now = [], at(day)
        for g in facts:
            f = to_fact(g, text, day)
            cands = find_candidates(f, self.mem.s, self.mem.v)
            d = self.mem._apply_ablation(self.mem._decide(f, cands, build_all(f, cands, self.mem.s, now)))
            mid = self.mem.ex.apply(d, now, f)
            if d.action in ("RETAIN", "ARCHIVE") and mid:
                self.fid_of[mid] = g["fid"]
            out.append({"fid": g["fid"], "action": MAP.get(d.action, d.action),
                        "target_fid": self.fid_of.get(d.target_id), "reason": d.reason})
        return out

    def maintain(self, day):
        self.mem.maintain(now=at(day))

    def answer_context(self, question, day):
        return self.mem.recall_text(question, now=at(day))

    def state(self):
        out = []
        for m in self.mem.s.all():
            status = "current" if m["status"] == "active" else ("merged" if m["merged_into"] else "historical")
            out.append({"text": m["text"], "status": status})
        return out


class NaiveAdapter:
    def __init__(self):
        self.reset()

    def reset(self):
        self.m = NaiveMemory()

    def ingest(self, text, day):
        return self.m.remember(text, now=at(day))

    def ingest_facts(self, facts, text, day):
        out = []
        for g in facts:
            self.m.v.add(f"n_{uuid.uuid4().hex[:8]}", g["text"], g["subject"])
            out.append({"fid": g["fid"], "action": "ADD", "target_fid": None, "reason": "naive"})
        return out

    def maintain(self, day):
        pass

    def answer_context(self, question, day):
        return self.m.recall_text(question, now=at(day))

    def state(self):
        return [{"text": t, "status": "current"} for t in self.m.v.col.get()["documents"]]


ADAPTERS = {
    "naive": NaiveAdapter,
    "rules": lambda: RecallAdapter("rules"),
    "llm": lambda: RecallAdapter("llm"),
    "learned": lambda: RecallAdapter("learned"),
}