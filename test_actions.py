from datetime import datetime, timedelta

import pytest

from contradiction import find_candidates
from executor import Decision, Executor
from extractor import Fact
from features import build_all
from policy_rules import decide
from store import Store
from vector_index import VectorIndex

BASE = datetime(2026, 1, 1)
day = lambda n: BASE + timedelta(days=n)


def F(text, subject, type="stable", replaces=False, conf=0.95, offset=0, exp=None, src=""):
    f = Fact(text=text, subject=subject, type=type, confidence=conf,
             replaces_previous=replaces, valid_from_offset_days=offset, expires_in_days=exp)
    f.source = src
    return f


@pytest.fixture
def mem():
    s, v = Store(":memory:"), VectorIndex(ephemeral=True)
    return s, v, Executor(s, v)


def process(fact, mem, now):
    s, v, ex = mem
    cands = find_candidates(fact, s, v)
    d = decide(fact, cands, build_all(fact, cands, s, now))
    return d, ex.apply(d, now, fact)


def test_retain(mem):
    d, mid = process(F("User lives in Chennai", "residence"), mem, day(0))
    assert d.action == "RETAIN"
    assert mem[0].get(mid)["status"] == "active"


def test_noop_duplicate(mem):
    _, cid = process(F("User lives in Chennai", "residence"), mem, day(0))
    d, _ = process(F("User lives in Chennai", "residence"), mem, day(5))
    assert d.action == "NOOP"
    assert mem[0].count_active() == 1
    assert mem[0].get(cid)["access_count"] == 1


def test_archive(mem):
    s, v, _ = mem
    _, cid = process(F("User lives in Chennai", "residence"), mem, day(0))
    d, bid = process(F("User lives in Bangalore", "residence", replaces=True, offset=30,
                       src="I moved to Bangalore last month."), mem, day(240))
    assert d.action == "ARCHIVE"
    old = s.get(cid)
    assert old["status"] == "archived" and old["valid_to"].startswith("2026-07-30")  # Day 210
    assert s.get(bid)["status"] == "active"
    assert [x["text"] for x in v.search("where do I live?")] == ["User lives in Bangalore"]


def test_update(mem):
    s, _, _ = mem
    _, did = process(F("User has a dog named Buddy", "pets"), mem, day(0))
    d, uid = process(F("User has a dog named Scout", "pets", replaces=False,
                       src="Got another dog, his name is Scout."), mem, day(240))
    assert d.action == "UPDATE" and uid == did
    text = s.get(did)["text"]
    assert "Buddy" in text and "Scout" in text, text
    assert s.audit(did)[-1]["old_text"] == "User has a dog named Buddy"


def test_consolidate(mem):
    s, v, ex = mem
    ids = []
    for t in ["User likes dosa", "User likes biryani",
              "User dislikes mushrooms", "User loves filter coffee"]:
        ids.append(ex.apply(Decision("RETAIN"), day(0), F(t, "food", "preference")))
    merged = "Food: User likes dosa, biryani, filter coffee; dislikes mushrooms"
    mid = ex.apply(Decision("CONSOLIDATE", target_ids=ids, merged_text=merged,
                            reason="4 fragments"), day(100))
    assert [m["id"] for m in s.by_subject("food")] == [mid]
    assert all(s.get(i)["merged_into"] == mid for i in ids)
    assert v.search("what food do I like?")[0]["id"] == mid


def test_forget(mem):
    s, v, ex = mem
    tid = ex.apply(Decision("RETAIN"), day(240),
                   F("User is busy with exams this week", "schedule", "temporary", exp=7))
    ex.apply(Decision("FORGET", target_id=tid, reason="expired"), day(248))
    assert s.get(tid) is None and v.count() == 0
    assert s.audit(tid)[-1]["action"] == "FORGET"


def test_temporary_cannot_archive_stable(mem):
    s, _, _ = mem
    _, bid = process(F("User lives in Bangalore", "residence"), mem, day(0))
    d, _ = process(F("User is in Delhi", "residence", "temporary", replaces=True, exp=3), mem, day(10))
    assert d.action == "RETAIN"
    assert s.get(bid)["status"] == "active"


def test_rollback_keeps_stores_in_sync(mem):
    s, v, ex = mem
    _, cid = process(F("User lives in Chennai", "residence"), mem, day(0))

    def boom(*a, **k):
        raise RuntimeError("chroma down")
    v.add = boom  # archive succeeds in Chroma, then the add of Bangalore fails

    with pytest.raises(RuntimeError):
        process(F("User lives in Bangalore", "residence", replaces=True), mem, day(240))
    assert s.get(cid)["status"] == "active"
    assert s.count_active() == 1
    assert v.search("where do I live?", statuses=("active",))[0]["id"] == cid


def test_archive_without_nli_conflict(mem):
    s, _, _ = mem
    _, sid = process(F("User is learning Spanish", "education"), mem, day(0))
    d, _ = process(F("User is learning Japanese", "education", replaces=True,
                     src="Gave up Spanish, I'm learning Japanese now."), mem, day(90))
    assert d.action == "ARCHIVE"
    assert s.get(sid)["status"] == "archived"


def test_negation_archives_even_if_flag_missed(mem):
    s, _, _ = mem
    _, bid = process(F("User plays badminton every weekend", "hobbies"), mem, day(0))
    d, _ = process(F("User does not play badminton", "hobbies", replaces=False), mem, day(150))
    assert d.action == "ARCHIVE"
    assert s.get(bid)["status"] == "archived"