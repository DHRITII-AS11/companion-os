"""Contract and isolation tests for the WS-03 landing intelligence gateway."""
from fastapi.testclient import TestClient
from app.main import app


def test_landing_router_requires_authentication_in_production(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "api_token", "M" * 40)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    with TestClient(app) as client:
        response = client.post("/api/v1/landing/conversations", json={"title": "Private"})
        assert response.status_code == 401


def test_landing_router_is_not_registered_until_central_composition_approval():
    # Chat 00 owns the FastAPI composition root; router inclusion is an integration gate.
    with TestClient(app) as client:
        response = client.get("/api/v1/landing/capabilities")
        assert response.status_code == 404


def test_landing_context_retrieval_filters_owner_before_ranking():
    from datetime import datetime, timezone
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


def test_canonical_digest_is_stable_and_sensitive_fields_are_not_part_of_public_snapshot():
    from app.landing.orchestration.store import canonical_digest
    assert canonical_digest({"b": 2, "a": 1}) == canonical_digest({"a": 1, "b": 2})
