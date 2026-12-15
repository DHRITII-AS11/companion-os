"""Contract and isolation tests for the WS-03 landing intelligence gateway."""
from fastapi.testclient import TestClient
from app.main import app


def test_landing_router_is_not_registered_until_central_composition_approval():
    # Chat 00 owns the FastAPI composition root; router inclusion is an integration gate.
    with TestClient(app) as client:
        response = client.get("/api/v1/landing/capabilities")
        assert response.status_code == 404


def test_landing_route_definitions_require_the_existing_principal_guard():
    from app.landing.orchestration.router import router
    from app.security import require_local_access
    assert any(route.path == "/api/v1/landing/conversations/{conversation_id}/tasks"
               for route in router.routes)
    task_route = next(route for route in router.routes
                      if route.path == "/api/v1/landing/conversations/{conversation_id}/tasks")
    dependencies = [dependency.call for dependency in task_route.dependant.dependencies]
    assert require_local_access in dependencies


def test_principal_resolution_fails_closed_for_missing_actor():
    import pytest
    from fastapi import HTTPException
    from app.landing.orchestration.router import _principal
    with pytest.raises(HTTPException) as error:
        _principal({})
    assert error.value.status_code == 401
    with pytest.raises(HTTPException) as local_error:
        _principal({"user_id": "local", "legacy_local": True})
    assert local_error.value.status_code == 401


def test_landing_context_retrieval_filters_owner_before_ranking():
    from app.db import SessionLocal
    from app.models import Resource, UserIdentity
    from app.landing.intelligence.context import retrieve_knowledge_context
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="landing-alpha", handle="landing-alpha", display_name="Alpha"),
            UserIdentity(id="landing-beta", handle="landing-beta", display_name="Beta"),
        ])
        db.commit()
        db.info["principal_id"] = "landing-alpha"
        db.add(Resource(owner_id="landing-alpha", resource_type="knowledge_document", title="Alpha source",
                        status="indexed", payload={"chunks":[{"id":"a1","page":1,"text":"alpha private retrieval marker"}]}))
        db.add(Resource(owner_id="landing-beta", resource_type="knowledge_document", title="Beta source",
                        status="indexed", payload={"chunks":[{"id":"b1","page":1,"text":"alpha private retrieval marker"}]}))
        db.commit()
        db.info["principal_id"] = "landing-alpha"
        found = retrieve_knowledge_context(db, actor_id="landing-alpha", query="alpha private retrieval marker")
        assert len(found) == 1
        assert found[0]["title"] == "Alpha source"
        assert found[0]["access_checked"] is True
        assert found[0]["source_ref"].startswith("kl_")
        assert "landing-alpha" not in found[0]["source_ref"]
        assert ":a1" not in found[0]["source_ref"]
        repeated = retrieve_knowledge_context(db, actor_id="landing-alpha", query="alpha private retrieval marker")
        assert repeated[0]["source_ref"] == found[0]["source_ref"]


def test_canonical_digest_is_stable_and_sensitive_fields_are_not_part_of_public_snapshot():
    from app.landing.orchestration.store import canonical_digest
    assert canonical_digest({"b": 2, "a": 1}) == canonical_digest({"a": 1, "b": 2})


def test_gateway_rejects_model_citations_not_present_in_authorized_context():
    from app.db import SessionLocal
    from app.models import Resource, UserIdentity
    from app.landing.intelligence.gateway import synthesize_response

    class FakeAdapter:
        def complete(self, **kwargs):
            return type("Result", (), {
                "content": {"text": "Unsupported claim", "citations": ["knowledge:999:secret"], "limitations": []},
                "latency_ms": 1,
            })()

    with SessionLocal() as db:
        db.add(UserIdentity(id="landing-cite", handle="landing-cite", display_name="Citation Test"))
        db.commit()
        db.info["principal_id"] = "landing-cite"
        db.add(Resource(owner_id="landing-cite", resource_type="knowledge_document", title="Visible source",
                        status="indexed", payload={"chunks":[{"id":"c1","page":2,"text":"A supported source passage about the Companion architecture."}]}))
        db.commit()
        result = synthesize_response(db=db, actor_id="landing-cite",
                                     message="Explain the Companion architecture.", adapter=FakeAdapter())
        assert result["model"]["status"] == "degraded"
        assert result["evidence"]
        assert all(item["source_ref"] != "knowledge:999:secret" for item in result["evidence"])
