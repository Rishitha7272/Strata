import uuid
from functools import lru_cache

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

import config


@lru_cache(maxsize=1)
def get_embedder() -> SentenceTransformer:
    return SentenceTransformer(config.EMBED_MODEL)


def embed(texts: list[str]) -> list[list[float]]:
    return get_embedder().encode(texts, normalize_embeddings=True).tolist()


class VectorIndex:
    def __init__(self, path: str = config.CHROMA_PATH, ephemeral: bool = False):
        settings = Settings(anonymized_telemetry=False)
        if ephemeral:
            # unique name so tests/eval runs never share state
            self.client = chromadb.EphemeralClient(settings=settings)
            name = f"memories_{uuid.uuid4().hex[:6]}"
        else:
            self.client = chromadb.PersistentClient(path=path, settings=settings)
            name = "memories"
        self.col = self.client.get_or_create_collection(
            name, metadata={"hnsw:space": "cosine"}
        )

    # ---------- writes ----------
    def add(self, mem_id, text, subject, status="active"):
        self.col.add(
            ids=[mem_id],
            documents=[text],
            embeddings=embed([text]),
            metadatas=[{"subject": subject, "status": status}],
        )

    def update_text(self, mem_id, text):
        self.col.update(ids=[mem_id], documents=[text], embeddings=embed([text]))

    def set_status(self, mem_id, status):
        meta = self.col.get(ids=[mem_id])["metadatas"][0]
        meta["status"] = status
        self.col.update(ids=[mem_id], metadatas=[meta])

    def delete(self, mem_id):
        self.col.delete(ids=[mem_id])

    # ---------- reads ----------
    def search(self, query, k=5, statuses=("active",), subject=None) -> list[dict]:
        if self.col.count() == 0:
            return []

        conds = [{"status": {"$in": list(statuses)}}]
        if subject:
            conds.append({"subject": subject})
        where = conds[0] if len(conds) == 1 else {"$and": conds}

        res = self.col.query(
            query_embeddings=embed([query]),
            n_results=min(k, self.col.count()),
            where=where,
        )
        out = []
        for i, doc, meta, dist in zip(res["ids"][0], res["documents"][0],
                                      res["metadatas"][0], res["distances"][0]):
            out.append({
                "id": i,
                "text": doc,
                "subject": meta["subject"],
                "status": meta["status"],
                "similarity": round(1 - dist, 4),  # cosine distance → similarity
            })
        return out

    def count(self) -> int:
        return self.col.count()

    # ---------- repair ----------
    def rebuild_from(self, store):
        """Wipe and re-index everything from SQLite (source of truth)."""
        existing = self.col.get()["ids"]
        if existing:
            self.col.delete(ids=existing)
        for m in store.all():
            self.add(m["id"], m["text"], m["subject"], m["status"])


# ---------- smoke test ----------
if __name__ == "__main__":
    from datetime import datetime, timedelta
    from store import Store

    BASE = datetime(2026, 1, 1)
    day = lambda n: BASE + timedelta(days=n)

    s = Store(":memory:")
    v = VectorIndex(ephemeral=True)

    facts = [
        ("User lives in Chennai", "residence", "stable"),
        ("User loves coffee", "drink_coffee", "preference"),
        ("User has a dog named Buddy", "pets", "stable"),
    ]
    ids = {}
    for text, subj, typ in facts:
        mid = s.insert(text, subj, typ, 0.95, now=day(0))
        v.add(mid, text, subj)
        ids[subj] = mid

    r = v.search("where do I live?", k=3)
    print("Q: where do I live? →", [(x["text"], x["similarity"]) for x in r])
    assert r[0]["id"] == ids["residence"]

    # Day 240: archive Chennai, add Bangalore
    s.archive(ids["residence"], now=day(240))
    v.set_status(ids["residence"], "archived")
    bid = s.insert("User lives in Bangalore", "residence", "stable", 0.95, now=day(240))
    v.add(bid, "User lives in Bangalore", "residence")

    active = v.search("where do I live?", k=3)
    both = v.search("where did I live before?", k=3, statuses=("active", "archived"))
    same_subj = v.search("Bangalore", k=5, subject="residence")

    print("Active only →", [x["text"] for x in active])
    print("Active + archived →", [(x["text"], x["status"]) for x in both])
    assert all(x["status"] == "active" for x in active)
    assert "User lives in Chennai" not in [x["text"] for x in active]
    assert {x["text"] for x in both} >= {"User lives in Chennai", "User lives in Bangalore"}
    assert [x["id"] for x in same_subj] == [bid]

    print("Step 2 OK")