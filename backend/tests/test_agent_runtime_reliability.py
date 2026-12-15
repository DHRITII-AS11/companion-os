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
            row.payload = {
                **row.payload,
                "execution_started_at": (datetime.now(timezone.utc) - timedelta(minutes=6)).isoformat(),
                "execution_heartbeat_at": datetime.now(timezone.utc).isoformat(),
            }
            db.commit()
        response = client.post(f"/api/v1/agents/plans/{plan['id']}/recover", json={"confirm": True})
        assert response.status_code == 409
        assert "has not expired" in response.json()["detail"]


def test_agent_plan_cancellation_is_terminal_and_cannot_cancel_running_execution():
    with TestClient(app) as client:
        proposed = client.post("/api/v1/agents/plans", json={
            "agent_key": "research",
            "objective": "Review project resources before deciding the next research action.",
            "steps": [{"tool": "resource.search", "arguments": {"query": "project"}}],
        }).json()

        cancelled = client.post(f"/api/v1/agents/plans/{proposed['id']}/cancel")
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"

        execute = client.post(
            f"/api/v1/agents/plans/{proposed['id']}/execute",
            json={"confirm": True},
        )
        assert execute.status_code == 409
        assert "Cancelled plans" in execute.json()["detail"]

        running = client.post("/api/v1/agents/plans", json={
            "agent_key": "research",
            "objective": "Inspect current project resources without starting duplicate work.",
            "steps": [{"tool": "resource.search", "arguments": {"query": "project"}}],
        }).json()
        with SessionLocal() as db:
            row = db.get(Resource, running["id"])
            row.status = "running"
            row.payload = {
                **row.payload,
                "execution_started_at": datetime.now(timezone.utc).isoformat(),
            }
            db.commit()

        denied = client.post(f"/api/v1/agents/plans/{running['id']}/cancel")
        assert denied.status_code == 409
        assert "Only proposed or blocked" in denied.json()["detail"]
        current = client.get(f"/api/v1/agents/plans/{running['id']}")
        assert current.status_code == 200
        assert current.json()["status"] == "running"


def test_agent_plan_checkpoint_edit_rejects_terminal_states():
    with TestClient(app) as client:
        plan = client.post("/api/v1/agents/plans", json={
            "agent_key": "research",
            "objective": "Inspect project resources before proposing a follow-up action.",
            "steps": [{"tool": "resource.search", "arguments": {"query": "project"}}],
        }).json()
        step_id = plan["steps"][0]["step_id"]
        cancelled = client.post(f"/api/v1/agents/plans/{plan['id']}/cancel")
        assert cancelled.status_code == 200

        edited = client.patch(
            f"/api/v1/agents/plans/{plan['id']}/steps/{step_id}",
            json={"arguments": {"query": "different project"}},
        )
        assert edited.status_code == 409


def test_agent_plans_memory_and_workspace_tools_are_principal_scoped(monkeypatch):
    from app.config import settings
    from app.models import Memory, UserIdentity
    from app.security import issue_principal_token

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="agent-alpha", handle="agent-alpha", display_name="Agent Alpha"),
            UserIdentity(id="agent-beta", handle="agent-beta", display_name="Agent Beta"),
        ])
        db.commit()
        db.add_all([
            Memory(owner_id="agent-alpha", category="private", content="alpha private agent context marker", importance=5),
            Memory(owner_id="agent-beta", category="private", content="beta private agent context marker", importance=5),
        ])
        db.commit()

    alpha_headers = {"Authorization": f"Bearer {issue_principal_token('agent-alpha')}"}
    beta_headers = {"Authorization": f"Bearer {issue_principal_token('agent-beta')}"}

    with TestClient(app) as client:
        alpha_plan = client.post("/api/v1/agents/plans", headers=alpha_headers, json={
            "agent_key": "research",
            "objective": "Review my private project context before proposing research actions.",
            "steps": [{"tool": "memory.search", "arguments": {"query": "alpha private agent context marker"}}],
        })
        assert alpha_plan.status_code == 200
        plan_id = alpha_plan.json()["id"]

        alpha_search = client.post(
            "/api/v1/agents/research/tools/memory.search",
            headers=alpha_headers,
            json={"arguments": {"query": "private agent context marker"}},
        )
        assert alpha_search.status_code == 200
        assert [item["content"] for item in alpha_search.json()["result"]["items"]] == [
            "alpha private agent context marker"
        ]

        created = client.post(
            "/api/v1/agents/engineer/tools/workspace.create",
            headers=alpha_headers,
            json={"confirm": True, "arguments": {"title": "Alpha Agent Workspace", "description": "Private workspace"}},
        )
        assert created.status_code == 200
        workspace_id = created.json()["result"]["id"]

        assert client.get(f"/api/v1/agents/plans/{plan_id}", headers=beta_headers).status_code == 404
        assert client.get("/api/v1/agents/plans", headers=beta_headers).json() == []

        beta_search = client.post(
            "/api/v1/agents/research/tools/memory.search",
            headers=beta_headers,
            json={"arguments": {"query": "private agent context marker"}},
        )
        assert beta_search.status_code == 200
        assert [item["content"] for item in beta_search.json()["result"]["items"]] == [
            "beta private agent context marker"
        ]

        cross_workspace_task = client.post(
            "/api/v1/agents/engineer/tools/workspace.task.create",
            headers=beta_headers,
            json={"confirm": True, "arguments": {
                "workspace_id": workspace_id,
                "title": "Cross-principal task",
                "description": "Must not attach to another principal's workspace.",
            }},
        )
        assert cross_workspace_task.status_code == 422

    with SessionLocal() as db:
        db.info["principal_id"] = "agent-alpha"
        workspace = db.get(Resource, workspace_id)
        assert workspace is not None and workspace.owner_id == "agent-alpha"
        assert db.query(Resource).filter(
            Resource.resource_type == "task",
            Resource.payload["workspace_id"].as_integer() == workspace_id,
        ).count() == 0


def test_stale_agent_worker_cannot_commit_checkpoint_or_local_side_effect():
    from sqlalchemy import update
    from app.agent_runtime import _cas_plan_checkpoint

    with SessionLocal() as seed:
        row = Resource(
            owner_id="local", resource_type="agent_plan",
            title="Stale worker protection",
            status="running",
            payload={
                "agent_key": "engineer",
                "steps": [{"step_id": "step-1", "tool": "workspace.create", "status": "running", "attempts": 1}],
                "execution_started_at": (datetime.now(timezone.utc) - timedelta(minutes=6)).isoformat(),
            },
        )
        seed.add(row)
        seed.commit()
        plan_id = row.id

    stale_session = SessionLocal()
    stale_session.info["principal_id"] = "local"
    stale_session.expire_on_commit = False
    try:
        stale_row = stale_session.get(Resource, plan_id)
        stale_updated_at = stale_row.updated_at
        winner_payload = {**stale_row.payload, "last_error": "Recovered by another worker"}
        stale_session.execute(
            update(Resource)
            .where(Resource.id == plan_id)
            .values(status="blocked", payload=winner_payload)
            .execution_options(synchronize_session=False)
        )
        stale_session.commit()
        stale_row.updated_at = stale_updated_at

        stale_session.add(Resource(
            resource_type="workspace",
            title="Stale worker side effect",
            status="active",
            payload={"description": "Must roll back with the stale checkpoint."},
        ))
        stale_session.flush()
        stale_payload = {
            **stale_row.payload,
            "steps": [{
                **stale_row.payload["steps"][0],
                "status": "completed",
                "result": {"id": 999, "type": "workspace"},
            }],
        }
        assert _cas_plan_checkpoint(stale_session, stale_row, stale_payload, "running") is False
    finally:
        stale_session.close()

    with SessionLocal() as verify:
        current = verify.get(Resource, plan_id)
        assert current.status == "blocked"
        assert current.payload["last_error"] == "Recovered by another worker"
        assert current.payload["steps"][0]["status"] == "running"
        assert verify.query(Resource).filter(
            Resource.resource_type == "workspace",
            Resource.title == "Stale worker side effect",
        ).count() == 0
