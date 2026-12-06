from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import Resource


def test_agent_registry_exposes_effective_scoped_capabilities():
    with TestClient(app) as client:
        response = client.get("/api/v1/agents/registry")
        assert response.status_code == 200
        agents = {item["key"]: item for item in response.json()}
        assert set(agents) == {
            "research", "tutor", "problem_solver", "engineer",
            "debugger", "career", "creator", "reviewer",
        }
        assert any(tool["name"] == "workspace.task.create" and tool["permission"] == "write"
                   for tool in agents["engineer"]["tools"])
        assert all(tool["permission"] == "read" for tool in agents["reviewer"]["tools"])


def test_agent_plan_execution_rejects_a_second_active_claim():
    with TestClient(app) as client:
        plan = client.post("/api/v1/agents/plans", json={
            "agent_key": "research",
            "objective": "Review project resources before proposing the next research step.",
            "steps": [{"tool": "resource.search", "arguments": {"query": "project"}}],
        }).json()
        with SessionLocal() as db:
            row = db.get(Resource, plan["id"])
            row.status = "running"
            row.payload = {**row.payload, "execution_started_at": datetime.now(timezone.utc).isoformat()}
            db.commit()
        response = client.post(f"/api/v1/agents/plans/{plan['id']}/execute", json={"confirm": True})
        assert response.status_code == 409
        assert "active execution" in response.json()["detail"]


def test_interrupted_agent_plan_requires_expired_lease_and_never_auto_replays():
    with TestClient(app) as client:
        plan = client.post("/api/v1/agents/plans", json={
            "agent_key": "engineer",
            "objective": "Create a task only after reviewing the current workspace state.",
            "steps": [{
                "tool": "workspace.task.create",
                "arguments": {"workspace_id": 999999, "title": "Recovery checkpoint", "description": "Inspect before retry."},
            }],
        }).json()
        with SessionLocal() as db:
            row = db.get(Resource, plan["id"])
            steps = list(row.payload["steps"])
            steps[0]["status"] = "running"
            steps[0]["attempts"] = 1
            row.status = "running"
            row.payload = {
                **row.payload,
                "steps": steps,
                "execution_started_at": (datetime.now(timezone.utc) - timedelta(minutes=6)).isoformat(),
            }
            db.commit()

        denied = client.post(f"/api/v1/agents/plans/{plan['id']}/recover", json={"confirm": False})
        assert denied.status_code == 409
        recovered = client.post(f"/api/v1/agents/plans/{plan['id']}/recover", json={"confirm": True})
        assert recovered.status_code == 200
        payload = recovered.json()
        assert payload["status"] == "blocked"
        assert payload["steps"][0]["status"] == "failed"
        assert payload["steps"][0]["attempts"] == 1
        assert "No automatic replay" in payload["last_error"]
        assert "execution_started_at" not in payload
        retried = client.post(f"/api/v1/agents/plans/{plan['id']}/execute", json={"confirm": True})
        assert retried.status_code == 200
        assert retried.json()["steps"][0]["attempts"] == 2


def test_agent_plan_recovery_refuses_a_live_execution_lease():
    with TestClient(app) as client:
        plan = client.post("/api/v1/agents/plans", json={
            "agent_key": "research",
            "objective": "Inspect current resources and identify relevant project context.",
            "steps": [{"tool": "resource.search", "arguments": {"query": "project"}}],
        }).json()
        with SessionLocal() as db:
            row = db.get(Resource, plan["id"])
            row.status = "running"
            row.payload = {**row.payload, "execution_started_at": datetime.now(timezone.utc).isoformat()}
            db.commit()
        response = client.post(f"/api/v1/agents/plans/{plan['id']}/recover", json={"confirm": True})
        assert response.status_code == 409
        assert "has not expired" in response.json()["detail"]
