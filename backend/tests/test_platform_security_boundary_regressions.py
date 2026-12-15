"""Additional Chat 00-owned security boundary regressions.

These tests cover the platform security primitives without changing any
workstream-owned route, guest-auth, AI, voice, or capability implementation.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import time
import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import select, update, delete

from app.db import SessionLocal
from app.models import Conversation, RateLimitBucket, Resource, WorkflowStep
from app.security import SlidingWindowRateLimiter, consume_shared_rate_limit, reject_secret_fields


@pytest.mark.parametrize(
    "payload",
    [
        {"nested": {"providerApiKey": "secret"}},
        {"items": [{"oauth_refresh_token": "secret"}]},
        {"metadata": {"private_key": "secret"}},
        {"sessionCookie": "secret"},
        {"authorization": {"bearer": "secret"}},
        {"custom": {"signing_key": "secret"}},
    ],
)
def test_secret_field_rejection_normalizes_nested_aliases(payload):
    with pytest.raises(HTTPException) as error:
        reject_secret_fields(payload)
    assert error.value.status_code == 422


def test_secret_field_rejection_allows_noncredential_content():
    reject_secret_fields({
        "title": "Project notes",
        "description": "A safe explanation of tokenization and authentication.",
        "metadata": {"provider": "example", "status": "connected"},
        "items": [{"label": "API design", "count": 3}],
    })


def test_sliding_window_rate_limiter_is_atomic_under_thread_contention():
    limiter = SlidingWindowRateLimiter(limit=7, window_seconds=60)
    with ThreadPoolExecutor(max_workers=32) as pool:
        outcomes = list(pool.map(lambda _: limiter.allow("same-client", now=100.0), range(64)))
    assert sum(outcomes) == 7
    assert limiter.allow("another-client", now=100.0) is True
    assert limiter.allow("same-client", now=161.0) is True


def test_resource_reads_and_bulk_updates_are_scoped_to_active_principal():
    with SessionLocal() as db:
        own = Resource(owner_id="alpha", resource_type="note", title="alpha-private", payload={})
        foreign = Resource(owner_id="beta", resource_type="note", title="beta-private", payload={})
        shared = Resource(owner_id=None, resource_type="course", title="public-course", payload={})
        unknown_shared = Resource(owner_id=None, resource_type="unclassified", title="unclassified", payload={})
        db.add_all([own, foreign, shared, unknown_shared])
        db.commit()
        own_id, foreign_id, shared_id, unknown_shared_id = own.id, foreign.id, shared.id, unknown_shared.id

    with SessionLocal() as db:
        db.info["principal_id"] = "alpha"
        visible = set(db.scalars(select(Resource.id)).all())
        assert own_id in visible
        assert foreign_id not in visible
        assert shared_id in visible
        assert unknown_shared_id not in visible

        db.execute(
            update(Resource)
            .where(Resource.id.in_([own_id, foreign_id]))
            .values(status="reviewed")
        )
        db.commit()

    with SessionLocal() as db:
        statuses = {row.id: row.status for row in db.scalars(select(Resource)).all()}
        assert statuses[own_id] == "reviewed"
        assert statuses[foreign_id] == "active"


def test_message_and_workflow_step_cannot_be_created_under_foreign_parent():
    with SessionLocal() as db:
        foreign_conversation = Conversation(owner_id="beta", title="foreign")
        db.add(foreign_conversation)
        db.flush()
        foreign_conversation_id = foreign_conversation.id
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "alpha"
        db.add(WorkflowStep(
            workflow_id=999999,
            sequence=1,
            agent_key="test",
            instruction="must fail closed",
        ))
        with pytest.raises(PermissionError):
            db.flush()

    # A foreign conversation child is rejected by the same parent-ownership
    # invariant; test it in a fresh session after the failed flush rollback.
    with SessionLocal() as db:
        db.info["principal_id"] = "alpha"
        from app.models import Message
        db.add(Message(conversation_id=foreign_conversation_id, role="user", content="must fail"))
        with pytest.raises(PermissionError):
            db.flush()


def test_shared_catalogue_resources_are_read_only_for_principal_sessions():
    with SessionLocal() as db:
        shared = Resource(owner_id=None, resource_type="course", title="catalogue", payload={})
        db.add(shared)
        db.commit()
        shared_id = shared.id

    with SessionLocal() as db:
        db.info["principal_id"] = "alpha"
        row = db.get(Resource, shared_id)
        assert row is not None
        row.title = "tampered"
        with pytest.raises(PermissionError, match="read-only"):
            db.flush()


def test_structured_model_adapter_uses_https_and_bounded_json_response(monkeypatch):
    from app.config import settings
    from app.llm import complete_json

    captured = {}

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": '{"ok": true}'}}]}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return Response()

    monkeypatch.setattr(settings, "ai_api_key", "test-provider-key")
    monkeypatch.setattr(settings, "ai_model", "test-model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr("app.llm.httpx.post", fake_post)

    assert complete_json("system", "untrusted user input") == {"ok": True}
    assert captured["url"] == "https://provider.example/v1/chat/completions"
    assert captured["follow_redirects"] is False
    assert captured["timeout"].connect == 8.0
    assert captured["json"]["max_tokens"] == 900


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        '"string"',
        "not-json",
        "x" * 16_001,
    ],
)
def test_structured_model_adapter_rejects_nonobject_invalid_and_oversized_output(monkeypatch, content):
    from app.config import settings
    from app.llm import ModelProviderError, complete_json

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": content}}]}

    monkeypatch.setattr(settings, "ai_api_key", "test-provider-key")
    monkeypatch.setattr(settings, "ai_model", "test-model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr("app.llm.httpx.post", lambda *args, **kwargs: Response())

    with pytest.raises(ModelProviderError):
        complete_json("system", "untrusted user input")


def test_structured_model_adapter_rejects_non_tls_remote_provider(monkeypatch):
    from app.config import settings
    from app.llm import ModelProviderError, complete_json

    monkeypatch.setattr(settings, "ai_api_key", "test-provider-key")
    monkeypatch.setattr(settings, "ai_model", "test-model")
    monkeypatch.setattr(settings, "ai_base_url", "http://provider.example/v1")

    with pytest.raises(ModelProviderError, match="HTTPS"):
        complete_json("system", "input")


@pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_RATE_LIMIT_TESTS") != "1",
    reason="PostgreSQL concurrency test runs only in its dedicated CI step",
)
def test_shared_postgres_rate_limit_is_atomic_under_concurrency(monkeypatch):
    """Use the dedicated PostgreSQL URL, bypassing the SQLite test conftest engine."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    import app.security as security

    database_url = os.getenv("TEST_MIGRATION_DATABASE_URL", "")
    assert database_url.startswith("postgresql"), "TEST_MIGRATION_DATABASE_URL must target PostgreSQL"
    pg_engine = create_engine(database_url, pool_pre_ping=True)
    assert pg_engine.dialect.name == "postgresql"

    pg_sessions = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    # backend/tests/conftest.py deliberately pins the application test engine to
    # SQLite. Patch only this test's security-module session factory so the
    # shared limiter is exercised against independent PostgreSQL connections.
    monkeypatch.setattr(security, "SessionLocal", pg_sessions)

    window_seconds = 600
    limit = 13
    client_key = f"phase7-postgres-concurrency-{uuid.uuid4().hex}"
    window_start_epoch = int(time.time() // window_seconds) * window_seconds
    bucket_key = hashlib.sha256(f"{client_key}:{window_start_epoch}".encode()).hexdigest()

    try:
        with ThreadPoolExecutor(max_workers=24) as pool:
            outcomes = list(pool.map(
                lambda _: security.consume_shared_rate_limit(client_key, limit, window_seconds),
                range(80),
            ))

        assert sum(outcomes) == limit
        with pg_sessions() as db:
            row = db.get(RateLimitBucket, bucket_key)
            assert row is not None
            assert row.request_count == 80
    finally:
        with pg_sessions() as db:
            db.execute(delete(RateLimitBucket).where(RateLimitBucket.bucket_key == bucket_key))
            db.commit()
        pg_engine.dispose()
