import hashlib

from fastapi.testclient import TestClient
from app.main import app


def _create_project(client):
    return client.post("/api/v4/academy/projects", json={
        "title": "Project Forge Runtime", "objective": "Build a small API with validation, persistence and automated tests.",
        "requirements": ["Create endpoints", "Validate requests", "Write tests"], "tech_stack": ["Python", "FastAPI"],
        "milestones": ["Requirements", "Implementation", "Tests"]
    }).json()


def test_project_forge_artifact_storage_path_security_and_revisions():
    with TestClient(app) as client:
        project = _create_project(client)
        pid = project["id"]
        artifact = client.post(f"/api/v4/academy/projects/{pid}/artifacts", json={
            "path": "src/main.py", "kind": "source", "language": "python", "content": "print('hello project')\n"
        })
        assert artifact.status_code == 200
        aid = artifact.json()["id"]
        listing = client.get(f"/api/v4/academy/projects/{pid}/artifacts")
        assert listing.status_code == 200 and listing.json()[0]["path"] == "src/main.py"
        assert "content" not in listing.json()[0]
        project_list = client.get("/api/v4/academy/projects").json()
        assert "content" not in project_list[0]["artifacts"][0]
        changed = client.patch(f"/api/v4/academy/projects/{pid}/artifacts/{aid}", json={"content": "print('updated')\n"})
        assert changed.status_code == 200
        duplicate = client.post(f"/api/v4/academy/projects/{pid}/artifacts", json={"path":"src/main.py","content":"again"})
        traversal = client.post(f"/api/v4/academy/projects/{pid}/artifacts", json={"path":"../secrets.txt","content":"secret"})
        secret = client.post(f"/api/v4/academy/projects/{pid}/artifacts", json={"path":"config.txt","content":"-----BEGIN PRIVATE KEY-----"})
        assert duplicate.status_code == 409
        assert traversal.status_code == 422
        assert secret.status_code == 422
        removed = client.delete(f"/api/v4/academy/projects/{pid}/artifacts/{aid}")
        assert removed.status_code == 200


def test_project_forge_code_execution_is_sandboxed_and_persisted(monkeypatch):
    import app.academy_workflows as workflows
    with TestClient(app) as client:
        project = _create_project(client)
        calls = []
        def fake_runner(files, entrypoint, stdin, timeout):
            calls.append((files, entrypoint, stdin, timeout))
            return {"status":"passed","exit_code":0,"stdout":"hello\n","stderr":"","execution_ms":12,"isolation":"docker-no-network"}
        monkeypatch.setattr(workflows, "run_python", fake_runner)
        response = client.post(f"/api/v4/academy/projects/{project['id']}/run", json={
            "language":"python", "files":[{"name":"main.py","content":"print('hello')"}], "entrypoint":"main.py", "stdin":"", "timeout_seconds":4
        })
        assert response.status_code == 200 and response.json()["isolation"] == "docker-no-network"
        assert calls and calls[0][3] == 4
        detail = client.get(f"/api/v4/academy/projects")
        saved = next(item for item in detail.json() if item["id"] == project["id"])
        assert saved["last_execution"]["status"] == "passed"
        invalid = client.post(f"/api/v4/academy/projects/{project['id']}/run", json={
            "language":"python", "files":[{"name":"main.py","content":"print(1)"}], "entrypoint":"missing.py"
        })
        assert invalid.status_code == 422


def test_project_forge_github_publish_requires_confirmation_and_persists_history(monkeypatch):
    import app.academy_workflows as workflows
    with TestClient(app) as client:
        project = _create_project(client)
        client.post(f"/api/v4/academy/projects/{project['id']}/artifacts", json={"path":"README.md","kind":"readme","content":"# Project\n\nA practical project artifact."})
        calls = []
        monkeypatch.setattr(workflows, "publish_github_file", lambda db, owner, repository, path, content, **kwargs: calls.append((owner, repository, path, content, kwargs)) or {"published":True,"html_url":f"https://github.com/{owner}/{repository}/blob/main/{path}","commit":"abc123"})
        denied = client.post(f"/api/v4/academy/projects/{project['id']}/publish", json={"owner":"aman","repository":"companion","confirm_publish":False})
        assert denied.status_code == 409
        published = client.post(f"/api/v4/academy/projects/{project['id']}/publish", json={"owner":"aman","repository":"companion","confirm_publish":True})
        assert published.status_code == 200 and len(calls) == 2
        saved = next(item for item in client.get("/api/v4/academy/projects").json() if item["id"] == project["id"])
        assert len(saved["github_publish_history"]) == 1


def test_project_publish_records_partial_failure(monkeypatch):
    import app.academy_workflows as workflows
    from fastapi import HTTPException
    with TestClient(app) as client:
        project = _create_project(client)
        for path in ("README.md", "src/app.py"):
            client.post(f"/api/v4/academy/projects/{project['id']}/artifacts", json={"path":path,"content":"print('safe')"})
        count = {"n":0}
        def flaky_publish(db, owner, repository, path, content, **kwargs):
            count["n"] += 1
            if count["n"] == 2: raise HTTPException(502, "simulated GitHub failure")
            return {"published":True,"html_url":f"https://github.com/{owner}/{repository}/blob/main/{path}","commit":"abc123"}
        monkeypatch.setattr(workflows, "publish_github_file", flaky_publish)
        response = client.post(f"/api/v4/academy/projects/{project['id']}/publish", json={"owner":"aman","repository":"companion","confirm_publish":True})
        assert response.status_code == 502
        saved = next(item for item in client.get("/api/v4/academy/projects").json() if item["id"] == project["id"])
        assert saved["github_publish_history"][-1]["status"] == "partial"
        assert len(saved["github_publish_history"][-1]["files"]) == 1


def test_project_intent_planner_uses_configured_model_with_bounded_fallback(monkeypatch):
    import app.llm as llm
    with TestClient(app) as client:
        monkeypatch.setattr(llm, "model_is_configured", lambda: True)
        monkeypatch.setattr(llm, "complete_json", lambda *args, **kwargs: {
            "title":"Generated Secure API", "requirements":["Auth", "Validation", "Tests"],
            "tech_stack":["Python", "FastAPI", "PostgreSQL"], "milestones":["Plan", "Build", "Test", "Deploy"],
            "identified_skills":["Python", "API Security"], "risks":["Credential leakage"],
            "acceptance_criteria":["All tests pass", "Auth is enforced"]
        })
        response = client.post("/api/v4/academy/projects/plan", json={"intent":"Build a secure backend API for a learning application."})
        assert response.status_code == 200
        assert response.json()["plan_source"] == "configured-model-assisted"
        assert response.json()["title"] == "Generated Secure API"
        assert len(response.json()["requirements"]) == 3
        monkeypatch.setattr(llm, "complete_json", lambda *args, **kwargs: {"title":"", "requirements":[], "tech_stack":[]})
        fallback = client.post("/api/v4/academy/projects/plan", json={"intent":"Build a database-backed Python API with testing."})
        assert fallback.status_code == 200
        assert fallback.json()["plan_source"] == "configured-model-assisted"
        assert len(fallback.json()["requirements"]) >= 3


def test_project_forge_multifile_c_and_javascript_runs_keep_source_evidence(monkeypatch):
    import app.academy_workflows as workflows

    calls = []
    def fake_runner(files, entrypoint, stdin, timeout):
        calls.append((files, entrypoint, stdin, timeout))
        return {
            "status": "passed", "exit_code": 0, "stdout": "multi-file-ok\\n", "stderr": "",
            "execution_ms": 7, "isolation": "docker-networkless-readonly-resource-limited",
        }

    monkeypatch.setattr(workflows, "run_c", fake_runner)
    monkeypatch.setattr(workflows, "run_javascript", fake_runner)

    with TestClient(app) as client:
        project = _create_project(client)
        cases = [
            ("c", "src/main.c", [
                {"name": "src/main.c", "content": '#include "helper.h"\\nint main(void){return value();}'},
                {"name": "src/helper.c", "content": '#include "helper.h"\\nint value(void){return 0;}'},
                {"name": "src/helper.h", "content": "int value(void);"},
            ]),
            ("javascript", "src/main.js", [
                {"name": "src/main.js", "content": "const {value}=require('./helper'); console.log(value);"},
                {"name": "src/helper.js", "content": "module.exports={value:'multi-file-ok'};"},
            ]),
        ]
        for language, entrypoint, files in cases:
            response = client.post(f"/api/v4/academy/projects/{project['id']}/run", json={
                "language": language, "files": files, "entrypoint": entrypoint,
                "stdin": "", "timeout_seconds": 5,
            })
            assert response.status_code == 200
            execution = response.json()
            assert execution["status"] == "passed"
            assert {item["path"] for item in execution["source_files"]} == {item["name"] for item in files}
            for source in execution["source_files"]:
                original = next(item["content"] for item in files if item["name"] == source["path"])
                assert source["sha256"] == hashlib.sha256(original.encode("utf-8")).hexdigest()
                assert source["bytes"] == len(original.encode("utf-8"))

        saved = next(item for item in client.get("/api/v4/academy/projects").json() if item["id"] == project["id"])
        assert saved["last_execution"]["language"] == "javascript"
        assert len(saved["last_execution"]["source_files"]) == 2
        assert len(calls) == 2
