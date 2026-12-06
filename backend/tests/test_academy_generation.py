from fastapi.testclient import TestClient

from app.main import app


def test_goal_based_learning_path_generation_creates_ordered_capability_nodes(monkeypatch):
    import app.llm as llm
    monkeypatch.setattr(llm, "model_is_configured", lambda: False)
    with TestClient(app) as client:
        response = client.post("/api/v1/academy/generation/learning-path", json={
            "goal": "Become capable of building secure backend services",
            "target_outcome": "Build, test and deploy an authenticated API",
            "learner_level": "beginner",
            "node_count": 6,
        })
        assert response.status_code == 200, response.text
        created = response.json()
        assert created["node_count"] == 6
        assert created["generation_mode"] == "deterministic-scaffold"
        tree = client.get(f"/api/v1/academy/paths/{created['id']}")
        assert tree.status_code == 200
        nodes = tree.json()["nodes"]
        assert len(nodes) == 6
        assert nodes[0]["unlocked"] is True
        assert all(node["unlocked"] is False for node in nodes[1:])
        assert all(node["stage_count"] == 0 for node in nodes)
        assert all(node["objective"] for node in nodes)


def test_goal_based_learning_path_uses_configured_model_and_validates_nodes(monkeypatch):
    import app.llm as llm
    monkeypatch.setattr(llm, "model_is_configured", lambda: True)
    monkeypatch.setattr(llm, "complete_json", lambda *args, **kwargs: {
        "title": "Practical RAG Engineering",
        "description": "A progressive path for production RAG systems.",
        "nodes": [
            {"title": "Retrieval Foundations", "objective": "Explain retrieval and ranking fundamentals for RAG.", "level": "beginner", "prerequisite_indexes": [], "project": "Build a lexical retrieval baseline.", "domain": "rag"},
            {"title": "Chunking and Embeddings", "objective": "Design chunking and embedding strategies for source documents.", "level": "intermediate", "prerequisite_indexes": [0], "project": "Compare chunking strategies with a test corpus.", "domain": "rag"},
            {"title": "Retrieval Evaluation", "objective": "Evaluate retrieval quality with labelled queries and metrics.", "level": "intermediate", "prerequisite_indexes": [1], "project": "Build a retrieval evaluation harness.", "domain": "rag"},
            {"title": "Production RAG Capstone", "objective": "Integrate retrieval, grounded answers, safety and monitoring.", "level": "advanced", "prerequisite_indexes": [2], "project": "Build and test a source-grounded RAG application.", "domain": "rag"},
        ],
    })
    with TestClient(app) as client:
        response = client.post("/api/v1/academy/generation/learning-path", json={
            "goal": "Build production retrieval-augmented generation systems",
            "learner_level": "intermediate",
            "node_count": 4,
        })
        assert response.status_code == 200, response.text
        created = response.json()
        assert created["title"] == "Practical RAG Engineering"
        assert created["generation_mode"] == "configured-model-structured-generation"
        tree = client.get(f"/api/v1/academy/paths/{created['id']}").json()
        assert [node["title"] for node in tree["nodes"]] == [
            "Retrieval Foundations", "Chunking and Embeddings", "Retrieval Evaluation", "Production RAG Capstone"
        ]
        assert tree["nodes"][1]["status"] == "locked"


def test_goal_based_learning_path_can_use_knowledge_library_material(monkeypatch):
    import app.llm as llm
    monkeypatch.setattr(llm, "model_is_configured", lambda: False)
    with TestClient(app) as client:
        uploaded = client.post(
            "/api/v1/academy/knowledge",
            files={"file": ("rag-notes.txt", b"Retrieval augmented generation combines document retrieval with language model generation. Chunking determines the granularity of retrieved passages.", "text/plain")},
        )
        assert uploaded.status_code == 200, uploaded.text
        response = client.post("/api/v1/academy/generation/learning-path", json={
            "goal": "Learn retrieval augmented generation",
            "source_document_id": uploaded.json()["id"],
            "node_count": 4,
        })
        assert response.status_code == 200, response.text
        created = response.json()
        assert created["source_document"]["id"] == uploaded.json()["id"]
        tree = client.get(f"/api/v1/academy/paths/{created['id']}").json()
        for node in tree["nodes"]:
            detail = client.get(f"/api/v1/academy/skills/{node['id']}").json()
            assert detail["source_document_id"] == uploaded.json()["id"]
            assert detail["source_excerpt"]
