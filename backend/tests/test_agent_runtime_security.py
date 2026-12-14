from fastapi.testclient import TestClient

from app.main import app


def test_agent_plan_rejects_secret_fields_on_create_and_step_edit():
    with TestClient(app) as client:
        create_with_secret = client.post("/api/v1/agents/plans", json={
            "agent_key": "engineer",
            "objective": "Create a private engineering workspace",
            "steps": [{
                "tool": "workspace.create",
                "arguments": {"title": "Engineering workspace", "api_key": "must-not-persist"},
            }],
        })
        assert create_with_secret.status_code == 422

        created = client.post("/api/v1/agents/plans", json={
            "agent_key": "engineer",
            "objective": "Create a private engineering workspace",
            "steps": [{
                "tool": "workspace.create",
                "arguments": {"title": "Engineering workspace", "description": "Track implementation tasks"},
            }],
        })
        assert created.status_code == 200, created.text
        plan = created.json()
        step_id = plan["steps"][0]["step_id"]

        edited_with_secret = client.patch(
            f"/api/v1/agents/plans/{plan['id']}/steps/{step_id}",
            json={"arguments": {"title": "Engineering workspace", "password": "must-not-persist"}},
        )
        assert edited_with_secret.status_code == 422

        reloaded = client.get(f"/api/v1/agents/plans/{plan['id']}")
        assert reloaded.status_code == 200
        assert "password" not in reloaded.json()["steps"][0]["arguments"]
