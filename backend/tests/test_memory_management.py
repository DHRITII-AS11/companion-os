from fastapi.testclient import TestClient
from app.main import app


def test_memory_deduplication_ranked_search_and_lifecycle():
    with TestClient(app) as client:
        first = client.post("/api/v1/memory", json={
            "category": "preference", "content": "I prefer practical Python examples with tests.", "importance": 2, "tags": ["python"], "source_ref": "user-profile:learning-preferences"
        })
        assert first.status_code == 200 and first.json()["created"] is True
        assert first.json()["source_type"] == "user_explicit"
        assert first.json()["source_ref"] == "user-profile:learning-preferences"
        assert first.json()["confidence"] == 1.0
        duplicate = client.post("/api/v1/memory", json={
            "category": "preference", "content": "  I PREFER practical Python examples with tests. ", "importance": 5, "tags": ["testing", "python"]
        })
        assert duplicate.status_code == 200 and duplicate.json()["created"] is False
        assert duplicate.json()["id"] == first.json()["id"]
        assert duplicate.json()["importance"] == 5
        results = client.get("/api/v1/memory/search", params={"q": "Python examples tests"}).json()
        assert results and results[0]["id"] == first.json()["id"] and results[0]["score"] > 0
        assert results[0]["source_type"] == "user_explicit"
        assert results[0]["source_ref"] == "user-profile:learning-preferences"
        listed = client.get("/api/v1/memory").json()
        assert len([item for item in listed if item["id"] == first.json()["id"]]) == 1
        changed = client.patch(f"/api/v1/memory/{first.json()['id']}", json={"importance": 4, "tags": ["python", "engineering"]})
        assert changed.status_code == 200 and changed.json()["importance"] == 4
        assert changed.json()["source_ref"] == "user-profile:learning-preferences"
        deleted = client.delete(f"/api/v1/memory/{first.json()['id']}")
        assert deleted.status_code == 200
        missing = client.get("/api/v1/memory/search", params={"q": "Python examples tests"}).json()
        assert not any(item["id"] == first.json()["id"] for item in missing)


def test_hybrid_memory_retrieval_blends_local_embedding_scores(monkeypatch):
    import app.services as services
    from app.db import SessionLocal
    from app.models import Memory

    with SessionLocal() as db:
        first = Memory(owner_id="local", category="project", content="Building a local speech companion", importance=3, tags=["voice"])
        second = Memory(owner_id="local", category="learning", content="Studying binary search algorithms", importance=3, tags=["dsa"])
        db.add_all([first, second]); db.commit(); db.refresh(first); db.refresh(second)
        monkeypatch.setenv("COMPANION_EMBEDDING_MODEL", "/local/test-model")
        monkeypatch.setattr(services, "_semantic_memory_scores", lambda _query, _rows: {first.id: 0.95, second.id: -0.2})
        results = services.retrieve_memories(db, "phoneme synchronization", limit=5)
        assert results[0]["id"] == first.id
        assert results[0]["retrieval_mode"] == "hybrid-local-embeddings"


def test_memory_semantic_retrieval_does_not_return_unrelated_negative_similarity(monkeypatch):
    import app.services as services
    from app.db import SessionLocal
    from app.models import Memory

    with SessionLocal() as db:
        row = Memory(owner_id="local", category="project", content="Building a local speech companion", importance=3, tags=["voice"])
        db.add(row); db.commit(); db.refresh(row)
        monkeypatch.setenv("COMPANION_EMBEDDING_MODEL", "/local/test-model")
        monkeypatch.setattr(services, "_semantic_memory_scores", lambda _query, _rows: {row.id: -0.7})
        assert services.retrieve_memories(db, "quantum chromodynamics", limit=5) == []


def test_personal_ai_kernel_retrieves_owner_scoped_knowledge_sources(monkeypatch):
    import app.llm as llm

    monkeypatch.setattr(llm, "model_is_configured", lambda: False)
    source = (
        b"# B-tree indexes\n\nA B-tree keeps keys sorted and supports efficient equality and range lookups. "
        b"Balanced tree nodes maintain logarithmic height while inserts and deletes rebalance the structure."
    )
    with TestClient(app) as client:
        uploaded = client.post(
            "/api/v1/academy/knowledge",
            files={"file": ("btree-notes.md", source, "text/markdown")},
        )
        assert uploaded.status_code == 200
        document = uploaded.json()
        response = client.post(
            "/api/v1/kernel/chat",
            json={"message": "Explain how B-tree indexes support range lookups."},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["knowledge_sources"]
        citation = payload["knowledge_sources"][0]
        assert citation["document_id"] == document["id"]
        assert citation["document_title"] == document["title"]
        assert citation["chunk_id"].startswith("chunk-")
        assert citation["page"] == 1
        assert "Knowledge Library" in payload["reply"]
