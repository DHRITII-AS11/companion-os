from fastapi.testclient import TestClient
from app.main import app


def test_workspace_task_relationship_and_status_lifecycle():
    with TestClient(app) as client:
        workspace = client.post("/api/v1/productivity/workspaces", json={
            "title": "Learning Workspace", "description": "Build and track practical learning work.", "template": "learning"
        })
        assert workspace.status_code == 200
        workspace_id = workspace.json()["id"]
        task = client.post(f"/api/v1/productivity/workspaces/{workspace_id}/tasks", json={
            "title": "Implement linked list", "description": "Build insert and delete operations.", "priority": "high"
        })
        assert task.status_code == 200 and task.json()["workspace_id"] == workspace_id
        updated = client.patch(f"/api/v1/productivity/workspaces/{workspace_id}/tasks/{task.json()['id']}", json={"status": "in_progress"})
        assert updated.status_code == 200 and updated.json()["status"] == "in_progress"
        listed = client.get(f"/api/v1/productivity/workspaces/{workspace_id}/tasks")
        assert len(listed.json()) == 1
        wrong_workspace = client.post("/api/v1/productivity/workspaces/999999/tasks", json={"title": "No workspace"})
        assert wrong_workspace.status_code == 404


def test_creator_editor_revisions_and_guarded_publication_lifecycle():
    with TestClient(app) as client:
        made = client.post("/api/v1/productivity/creator/drafts", json={
            "title": "Binary Search Explained", "platform": "LinkedIn", "body": "Binary search reduces a sorted search interval by half.", "audience": "Junior developers"
        })
        assert made.status_code == 200
        draft_id = made.json()["id"]
        invalid_ready = client.post(f"/api/v1/productivity/creator/drafts/{draft_id}/transition", json={"state": "ready"})
        assert invalid_ready.status_code == 409
        review = client.post(f"/api/v1/productivity/creator/drafts/{draft_id}/transition", json={"state": "review"})
        assert review.status_code == 200 and review.json()["status"] == "review"
        edit = client.patch(f"/api/v1/productivity/creator/drafts/{draft_id}", json={"body": "Updated draft: binary search halves the interval, with O(log n) time on sorted data."})
        assert edit.status_code == 200 and edit.json()["revision"] == 2
        ready = client.post(f"/api/v1/productivity/creator/drafts/{draft_id}/transition", json={"state": "ready", "notes": "Claims reviewed and technical example checked."})
        assert ready.status_code == 200
        blocked_publish = client.post(f"/api/v1/productivity/creator/drafts/{draft_id}/transition", json={"state": "published", "notes": "User confirmed manual publication."})
        assert blocked_publish.status_code == 409
        published = client.post(f"/api/v1/productivity/creator/drafts/{draft_id}/mark-published", json={"confirm_publish": True, "notes": "User confirmed the post was published manually."})
        assert published.status_code == 200 and published.json()["publication_state"] == "manually_confirmed"
        immutable = client.patch(f"/api/v1/productivity/creator/drafts/{draft_id}", json={"body": "Do not mutate published content"})
        assert immutable.status_code == 409


def test_generic_resource_crud_cannot_bypass_task_or_creator_invariants():
    with TestClient(app) as client:
        blocked_task = client.post("/api/v1/resources/task", json={"title": "Orphan task", "payload": {}})
        blocked_draft = client.post("/api/v1/resources/content_draft", json={"title": "Unreviewed publish", "status": "published", "payload": {}})
        assert blocked_task.status_code == 409
        assert blocked_draft.status_code == 409
        draft = client.post("/api/v1/productivity/creator/drafts", json={"title": "Guarded draft", "body": "A draft body with enough content for review.", "platform": "Blog"}).json()
        bypass = client.patch(f"/api/v1/resources/content_draft/{draft['id']}", json={"status": "published"})
        assert bypass.status_code == 409


def test_editing_ready_creator_draft_invalidates_review_before_publish():
    with TestClient(app) as client:
        draft=client.post("/api/v1/productivity/creator/drafts",json={"title":"Reviewed content","platform":"Blog","body":"This is a reviewed draft with enough content to pass the minimum review threshold."}).json()
        client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"review"})
        ready=client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"ready","notes":"Reviewed for accuracy and quality."})
        assert ready.json()["status"]=="ready"
        edited=client.patch(f"/api/v1/productivity/creator/drafts/{draft['id']}",json={"body":"This revised content has changed after the previous review and needs review again."})
        assert edited.status_code==200 and edited.json()["status"]=="review"
        bypass=client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/mark-published",json={"confirm_publish":True})
        assert bypass.status_code==409


def test_external_publication_failure_locks_draft_until_explicit_reconciliation(monkeypatch):
    from fastapi import HTTPException
    import app.productivity as productivity

    calls = []
    def uncertain_provider_result(*_args, **_kwargs):
        calls.append("attempted")
        raise HTTPException(502, "Provider response was lost after request submission.")

    monkeypatch.setattr(productivity, "publish_linkedin_text_post", uncertain_provider_result)
    with TestClient(app) as client:
        draft = client.post("/api/v1/productivity/creator/drafts", json={
            "title": "Publication recovery test",
            "platform": "LinkedIn",
            "body": "A reviewed post with enough detail to test duplicate publication protection.",
        }).json()
        draft_id = draft["id"]
        assert client.post(
            f"/api/v1/productivity/creator/drafts/{draft_id}/transition",
            json={"state": "review"},
        ).status_code == 200
        assert client.post(
            f"/api/v1/productivity/creator/drafts/{draft_id}/transition",
            json={"state": "ready", "notes": "Reviewed content and checked claims."},
        ).status_code == 200

        failed = client.post(
            f"/api/v1/productivity/creator/drafts/{draft_id}/publish-linkedin",
            json={"confirm_publish": True},
        )
        assert failed.status_code == 502
        assert len(calls) == 1

        retry = client.post(
            f"/api/v1/productivity/creator/drafts/{draft_id}/publish-linkedin",
            json={"confirm_publish": True},
        )
        assert retry.status_code == 409
        assert len(calls) == 1

        unresolved = client.get("/api/v1/productivity/creator/drafts")
        stuck = next(item for item in unresolved.json() if item["id"] == draft_id)
        assert stuck["status"] == "publishing"
        assert stuck["publication_state"] == "outcome_unknown"

        denied = client.post(
            f"/api/v1/productivity/creator/drafts/{draft_id}/reconcile-publication",
            json={"state": "not_published", "notes": "Provider dashboard confirms no post exists."},
        )
        assert denied.status_code == 409
        reconciled = client.post(
            f"/api/v1/productivity/creator/drafts/{draft_id}/reconcile-publication",
            json={"state": "not_published", "confirm_reconcile": True,
                  "notes": "Provider dashboard confirms no post exists."},
        )
        assert reconciled.status_code == 200
        assert reconciled.json()["status"] == "review"
        assert reconciled.json()["publication_state"] == "not_published_reconciled"
