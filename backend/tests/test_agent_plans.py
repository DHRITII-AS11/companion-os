from fastapi.testclient import TestClient
from app.main import app


def test_read_only_agent_plan_requires_confirmation_and_is_idempotent():
    with TestClient(app) as client:
        proposed = client.post("/api/v1/agents/research/plans/propose", json={
            "objective": "Research the current learning progress and identify useful next actions."
        })
        assert proposed.status_code == 200
        plan = proposed.json()
        assert plan["status"] == "proposed"
        assert all(step["tool"] in {"resource.search", "memory.search", "analytics.growth"} for step in plan["steps"])
        denied = client.post(f"/api/v1/agents/plans/{plan['id']}/execute", json={"confirm": False})
        assert denied.status_code == 409
        executed = client.post(f"/api/v1/agents/plans/{plan['id']}/execute", json={"confirm": True})
        assert executed.status_code == 200 and executed.json()["status"] == "completed"
        assert all(step["status"] == "completed" for step in executed.json()["steps"])
        audit_before = len(client.get("/api/v1/resources/agent_tool_execution").json())
        repeated = client.post(f"/api/v1/agents/plans/{plan['id']}/execute", json={"confirm": True})
        audit_after = len(client.get("/api/v1/resources/agent_tool_execution").json())
        assert repeated.status_code == 200 and audit_after == audit_before


def test_agent_plan_failure_checkpoint_edit_and_retry():
    with TestClient(app) as client:
        workspace = client.post("/api/v1/productivity/workspaces", json={"title": "Agent Plan Workspace", "template": "engineering"}).json()
        plan = client.post("/api/v1/agents/plans", json={
            "agent_key": "engineer",
            "objective": "Create a task after reviewing the relevant local project resources.",
            "steps": [
                {"tool": "resource.search", "arguments": {"query": "project"}},
                {"tool": "workspace.task.create", "arguments": {"workspace_id": 999999, "title": "Implement project test coverage", "description": "Add tests and record the execution evidence."}},
            ],
        })
        assert plan.status_code == 200
        plan = plan.json()
        denied = client.post("/api/v1/agents/plans", json={
            "agent_key": "reviewer", "objective": "Try to create an unauthorized task in a workspace.",
            "steps": [{"tool": "workspace.task.create", "arguments": {"workspace_id": workspace["id"], "title": "No permission", "description": "This should be denied."}}],
        })
        assert denied.status_code == 403
        first = client.post(f"/api/v1/agents/plans/{plan['id']}/execute", json={"confirm": True}).json()
        assert first["status"] == "blocked"
        assert first["steps"][0]["status"] == "completed"
        assert first["steps"][1]["status"] == "failed"
        failed_id = first["steps"][1]["step_id"]
        patched = client.patch(f"/api/v1/agents/plans/{plan['id']}/steps/{failed_id}", json={
            "arguments": {"workspace_id": workspace["id"], "title": "Implement project test coverage", "description": "Add tests and record the execution evidence."}
        })
        assert patched.status_code == 200 and patched.json()["status"] == "proposed"
        retried = client.post(f"/api/v1/agents/plans/{plan['id']}/execute", json={"confirm": True}).json()
        assert retried["status"] == "completed"
        assert retried["steps"][0]["attempts"] == 1
        assert retried["steps"][1]["attempts"] == 2
        tasks = client.get(f"/api/v1/productivity/workspaces/{workspace['id']}/tasks").json()
        assert len(tasks) == 1 and tasks[0]["title"] == "Implement project test coverage"
