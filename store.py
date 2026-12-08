import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id            TEXT PRIMARY KEY,
    text          TEXT NOT NULL,
    subject       TEXT NOT NULL,
    type          TEXT NOT NULL CHECK (type IN ('stable','preference','temporary','event')),
    status        TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','archived')),
    confidence    REAL NOT NULL DEFAULT 1.0,
    valid_from    TEXT NOT NULL,
    valid_to      TEXT,
    expires_at    TEXT,
    access_count  INTEGER NOT NULL DEFAULT 0,
    last_accessed TEXT,
    merged_into   TEXT,
    created_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mem_subject ON memories(subject, status);
CREATE INDEX IF NOT EXISTS idx_mem_status  ON memories(status);

CREATE TABLE IF NOT EXISTS audit_log (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    time      TEXT NOT NULL,
    action    TEXT NOT NULL,
    memory_id TEXT,
    old_text  TEXT,
    new_text  TEXT,
    reason    TEXT,
    policy    TEXT
);
"""


def ts(dt: datetime | None) -> str | None:
    """All times stored as naive ISO strings so they compare correctly as text."""
    return dt.replace(tzinfo=None).isoformat(timespec="seconds") if dt else None


def parse(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s) if s else None


class Store:
    def __init__(self, path: str = config.DB_PATH):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self._depth = 0

    # ---------- transactions ----------
    @contextmanager
    def transaction(self):
        """Group several writes; rolls back all of them if anything fails."""
        self._depth += 1
        try:
            yield
            self._depth -= 1
            if self._depth == 0:
                self.conn.commit()
        except Exception:
            self._depth -= 1
            if self._depth == 0:
                self.conn.rollback()
            raise

    def _commit(self):
        if self._depth == 0:
            self.conn.commit()

    # ---------- writes ----------
    def insert(self, text, subject, type, confidence, now,
               valid_from=None, expires_at=None, mem_id=None) -> str:
        mem_id = mem_id or f"m_{uuid.uuid4().hex[:8]}"
        self.conn.execute(
            """INSERT INTO memories
               (id, text, subject, type, confidence, valid_from, expires_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (mem_id, text, subject, type, confidence,
             ts(valid_from or now), ts(expires_at), ts(now)),
        )
        self._commit()
        return mem_id

    def update_text(self, mem_id, new_text, now, confidence=None):
        if confidence is None:
            self.conn.execute("UPDATE memories SET text=? WHERE id=?", (new_text, mem_id))
        else:
            self.conn.execute("UPDATE memories SET text=?, confidence=? WHERE id=?",
                              (new_text, confidence, mem_id))
        self._commit()

    def archive(self, mem_id, now, valid_to=None, merged_into=None):
        self.conn.execute(
            "UPDATE memories SET status='archived', valid_to=?, merged_into=? WHERE id=?",
            (ts(valid_to or now), merged_into, mem_id),
        )
        self._commit()

    def delete(self, mem_id):
        self.conn.execute("DELETE FROM memories WHERE id=?", (mem_id,))
        self._commit()

    def bump_access(self, ids, now):
        self.conn.executemany(
            "UPDATE memories SET access_count = access_count + 1, last_accessed=? WHERE id=?",
            [(ts(now), i) for i in ids],
        )
        self._commit()

    def log(self, action, memory_id, now, reason="", old_text=None,
            new_text=None, policy="rules"):
        self.conn.execute(
            """INSERT INTO audit_log (time, action, memory_id, old_text, new_text, reason, policy)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (ts(now), action, memory_id, old_text, new_text, reason, policy),
        )
        self._commit()

    # ---------- reads ----------
    def _rows(self, sql, params=()):
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def get(self, mem_id) -> dict | None:
        rows = self._rows("SELECT * FROM memories WHERE id=?", (mem_id,))
        return rows[0] if rows else None

    def get_many(self, ids) -> list[dict]:
        if not ids:
            return []
        q = ",".join("?" * len(ids))
        return self._rows(f"SELECT * FROM memories WHERE id IN ({q})", tuple(ids))

    def by_subject(self, subject, status="active") -> list[dict]:
        return self._rows("SELECT * FROM memories WHERE subject=? AND status=?",
                          (subject, status))

    def all(self, status=None) -> list[dict]:
        if status:
            return self._rows("SELECT * FROM memories WHERE status=?", (status,))
        return self._rows("SELECT * FROM memories")

    def subjects(self) -> list[str]:
        """Existing active subjects; passed to the extractor so labels stay consistent."""
        return [r["subject"] for r in
                self._rows("SELECT DISTINCT subject FROM memories WHERE status='active'")]

    def expired(self, now) -> list[dict]:
        return self._rows(
            """SELECT * FROM memories
               WHERE type='temporary' AND expires_at IS NOT NULL AND expires_at < ?""",
            (ts(now),),
        )

    def history(self, subject) -> list[dict]:
        return self._rows("SELECT * FROM memories WHERE subject=? ORDER BY valid_from",
                          (subject,))

    def audit(self, memory_id=None) -> list[dict]:
        if memory_id:
            return self._rows("SELECT * FROM audit_log WHERE memory_id=? ORDER BY id",
                              (memory_id,))
        return self._rows("SELECT * FROM audit_log ORDER BY id")

    def count_active(self) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) FROM memories WHERE status='active'").fetchone()[0]


# ---------- smoke test ----------
if __name__ == "__main__":
    from datetime import timedelta

    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)

    s = Store(":memory:")

    # Day 0: retain
    cid = s.insert("User lives in Chennai", "residence", "stable", 0.95, now=day(0))
    s.log("RETAIN", cid, day(0), reason="new fact", new_text="User lives in Chennai")

    # Day 240: archive Chennai + retain Bangalore in ONE transaction
    with s.transaction():
        s.archive(cid, now=day(240))
        bid = s.insert("User lives in Bangalore", "residence", "stable", 0.95, now=day(240))
        s.log("ARCHIVE", cid, day(240), reason="contradiction 0.96 with new residence fact")
        s.log("RETAIN", bid, day(240), reason="replaces archived residence")

    # Update
    did = s.insert("User has a dog named Buddy", "pets", "stable", 0.95, now=day(0))
    s.update_text(did, "User has two dogs, Buddy and Scout", now=day(240))

    # Rollback check
    try:
        with s.transaction():
            s.insert("should vanish", "test", "event", 0.5, now=day(1))
            raise RuntimeError("simulated Chroma failure")
    except RuntimeError:
        pass

    assert s.get(cid)["status"] == "archived"
    assert s.get(bid)["status"] == "active"
    assert s.get(did)["text"] == "User has two dogs, Buddy and Scout"
    assert not s.by_subject("test")
    assert s.count_active() == 2

    print("Active:", [m["text"] for m in s.all("active")])
    print("History:", [(m["text"], m["valid_from"][:10], m["valid_to"] and m["valid_to"][:10])
                       for m in s.history("residence")])
    print("Audit rows:", len(s.audit()))
    print("Step 1 OK")
    