from fastapi.testclient import TestClient
from app.main import app


def test_skill_intelligence_api_and_idempotent_refresh_request():
    with TestClient(app) as client:
        response = client.get("/api/v4/academy/intelligence")
        assert response.status_code == 200
        payload = response.json()
        assert payload["tracks"]
        assert payload["skills"]
        assert "Lesson completion is progress, not proof of competence." in payload["principles"]
        skill = next(item for item in payload["skills"] if item["assessment_problem_id"] if "assessment_problem_id" in item)
        first = client.post(f"/api/v4/academy/intelligence/skills/{skill['skill_id']}/refresh", json={"note":"Retention check"})
        second = client.post(f"/api/v4/academy/intelligence/skills/{skill['skill_id']}/refresh", json={"note":"Duplicate"})
        assert first.status_code == second.status_code == 200
        assert first.json()["id"] == second.json()["id"]
        assert first.json()["xp_impact"] == 0
