from fastapi.testclient import TestClient
from app.main import app


def test_memory_deduplication_ranked_search_and_lifecycle():
    with TestClient(app) as client:
        first = client.post("/api/v1/memory", json={
            "category": "preference", "content": "I prefer practical Python examples with tests.", "importance": 2, "tags": ["python"]
        })
        assert first.status_code == 200 and first.json()["created"] is True
        duplicate = client.post("/api/v1/memory", json={
            "category": "preference", "content": "  I PREFER practical Python examples with tests. ", "importance": 5, "tags": ["testing", "python"]
        })
        assert duplicate.status_code == 200 and duplicate.json()["created"] is False
        assert duplicate.json()["id"] == first.json()["id"]
        assert duplicate.json()["importance"] == 5
        results = client.get("/api/v1/memory/search", params={"q": "Python examples tests"}).json()
        assert results and results[0]["id"] == first.json()["id"] and results[0]["score"] > 0
        listed = client.get("/api/v1/memory").json()
        assert len([item for item in listed if item["id"] == first.json()["id"]]) == 1
        changed = client.patch(f"/api/v1/memory/{first.json()['id']}", json={"importance": 4, "tags": ["python", "engineering"]})
        assert changed.status_code == 200 and changed.json()["importance"] == 4
        deleted = client.delete(f"/api/v1/memory/{first.json()['id']}")
        assert deleted.status_code == 200
        missing = client.get("/api/v1/memory/search", params={"q": "Python examples tests"}).json()
        assert not any(item["id"] == first.json()["id"] for item in missing)


def test_hybrid_memory_retrieval_blends_local_embedding_scores(monkeypatch):
    import app.services as services
    from app.db import SessionLocal
    from app.models import Memory

    with SessionLocal() as db:
        first = Memory(category="project", content="Building a local speech companion", importance=3, tags=["voice"])
        second = Memory(category="learning", content="Studying binary search algorithms", importance=3, tags=["dsa"])
        db.add_all([first, second]); db.commit(); db.refresh(first); db.refresh(second)
        monkeypatch.setenv("COMPANION_EMBEDDING_MODEL", "/local/test-model")
        monkeypatch.setattr(services, "_semantic_memory_scores", lambda _query, _rows: {first.id: 0.95, second.id: -0.2})
        results = services.retrieve_memories(db, "phoneme synchronization", limit=5)
        assert results[0]["id"] == first.id
        assert results[0]["retrieval_mode"] == "hybrid-local-embeddings"
