from fastapi.testclient import TestClient

from app.main import app
from app.companion_intelligence import PACK, PACK_VERSION
from app.services import classify_intent


def test_intent_classifier_handles_conversational_phrases():
    assert classify_intent("Can you explain RAG to me?") == "learning"
    assert classify_intent("Please fix my backend API deployment") == "engineering"
    assert classify_intent("Help me prepare for a technical leadership interview") == "career"
    assert classify_intent("Write a LinkedIn post about my project") == "creator"


def test_curated_intelligence_pack_covers_skills_human_factors_and_visuals():
    categories = {item["category"] for item in PACK}
    assert {
        "high-demand-technology-skills",
        "human-communication",
        "leadership-and-execution",
        "platform-copilot",
        "visual-communication",
    }.issubset(categories)
    assert PACK_VERSION
    assert sum(len(item["chunks"]) for item in PACK) >= 35


def test_kernel_retrieves_curated_skill_and_leadership_knowledge():
    with TestClient(app) as client:
        skills = client.post(
            "/api/v1/kernel/chat",
            json={"message": "What should I learn for AI and LLM engineering careers?"},
        )
        assert skills.status_code == 200
        assert any(
            "AI, Machine Learning and LLM Engineering" in item["document_title"]
            for item in skills.json().get("knowledge_sources", [])
        )
        leadership = client.post(
            "/api/v1/kernel/chat",
            json={"message": "How can I improve technical leadership and team ownership?"},
        )
        assert leadership.status_code == 200
        assert any(
            "Leadership Playbook" in item["document_title"]
            for item in leadership.json().get("knowledge_sources", [])
        )


def test_kernel_asks_a_focused_follow_up_for_underspecified_requests():
    with TestClient(app) as client:
        response = client.post("/api/v1/kernel/chat", json={"message": "help me"})
        assert response.status_code == 200
        body = response.json()
        assert body["follow_up_questions"]
        assert body["follow_up_questions"][0] in body["reply"]



def test_platform_copilot_write_tools_require_confirmation_and_are_scoped():
    with TestClient(app) as client:
        tools = {item["name"]: item for item in client.get("/api/v1/agents/tools").json()}
        assert {"workspace.create", "goal.create", "reminder.create"}.issubset(tools)
        assert "career" in tools["goal.create"]["available_to"]

        blocked = client.post(
            "/api/v1/agents/career/tools/goal.create",
            json={"arguments": {"title": "Ship portfolio", "target": "Publish one reviewed full-stack project"}},
        )
        assert blocked.status_code == 409

        denied = client.post(
            "/api/v1/agents/tutor/tools/goal.create",
            json={"confirm": True, "arguments": {"title": "Ship portfolio", "target": "Publish one reviewed full-stack project"}},
        )
        assert denied.status_code == 403

        created = client.post(
            "/api/v1/agents/career/tools/goal.create",
            json={"confirm": True, "arguments": {"title": "Ship portfolio", "target": "Publish one reviewed full-stack project", "due_date": "2027-02-01"}},
        )
        assert created.status_code == 200
        assert created.json()["result"]["type"] == "goal"
        assert created.json()["status"] == "completed"
