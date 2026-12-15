"""Production-like authentication and tenant-isolation regression tests."""
import pytest
from types import SimpleNamespace
from fastapi.testclient import TestClient
from fastapi import HTTPException

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import Memory, UserIdentity
from app.security import issue_principal_token, verify_principal_token, require_local_access


def _seed_principals():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="stage-alpha", handle="stage-alpha", display_name="Stage Alpha"),
            UserIdentity(id="stage-beta", handle="stage-beta", display_name="Stage Beta"),
        ])
        db.commit()
        db.add_all([
            Memory(owner_id="stage-alpha", category="private", content="Alpha-only memory", importance=3, tags=[]),
            Memory(owner_id="stage-beta", category="private", content="Beta-only memory", importance=3, tags=[]),
            Memory(owner_id="local", category="private", content="Legacy local memory", importance=3, tags=[]),
        ])
        db.commit()


def test_staging_environment_fails_closed_without_credentials(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        response = client.get("/api/v1/memory")
        assert response.status_code == 401
        assert response.json()["detail"] == "Authentication required"


def test_principal_tokens_enforce_tenant_isolation_on_api_requests(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    alpha_token = issue_principal_token("stage-alpha")
    beta_token = issue_principal_token("stage-beta")

    with TestClient(app) as client:
        alpha = client.get("/api/v1/memory", headers={"Authorization": f"Bearer {alpha_token}"})
        beta = client.get("/api/v1/memory", headers={"Authorization": f"Bearer {beta_token}"})
        assert alpha.status_code == beta.status_code == 200
        assert [item["content"] for item in alpha.json()] == ["Alpha-only memory"]
        assert [item["content"] for item in beta.json()] == ["Beta-only memory"]


def test_master_api_token_is_never_a_user_session_outside_local_development(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    with TestClient(app) as client:
        response = client.get("/api/v1/memory", headers={"Authorization": f"Bearer {'M' * 48}"})
        assert response.status_code == 401
        assert "provisioning and token rotation" in response.json()["detail"].lower()


def test_production_rejects_master_credential_for_user_api_access(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    request = SimpleNamespace(state=SimpleNamespace())
    with SessionLocal() as db:
        with pytest.raises(HTTPException) as error:
            require_local_access(
                request,
                authorization="Bearer " + "M" * 48,
                db=db,
            )
    assert error.value.status_code == 401
    assert "principal access token" in error.value.detail.lower()


def test_inactive_principal_token_is_revoked_immediately(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    token = issue_principal_token("stage-alpha")
    with SessionLocal() as db:
        identity = db.get(UserIdentity, "stage-alpha")
        identity.is_active = False
        db.commit()

    with TestClient(app) as client:
        response = client.get("/api/v1/memory", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401
        assert response.json()["detail"] == "Principal is inactive or unknown"


def test_principal_token_verification_fails_closed_with_weak_signing_secret(monkeypatch):
    monkeypatch.setattr(settings, "principal_token_secret", "weak")
    with pytest.raises(HTTPException) as error:
        verify_principal_token("header.payload.signature")
    assert error.value.status_code == 503


def test_character_audio_and_alignment_assets_are_tenant_scoped(monkeypatch):
    import uuid
    from app.character_studio import service
    from app.models import Resource

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    alpha_token = issue_principal_token("stage-alpha")
    beta_token = issue_principal_token("stage-beta")

    audio_id = str(uuid.uuid4())
    alignment_id = str(uuid.uuid4())
    audio_path = service.AUDIO_DIR / f"{audio_id}.wav"
    alignment_dir = service.AUDIO_DIR / f"alignment_{alignment_id}"
    alignment_path = alignment_dir / "aligned.TextGrid"
    audio_path.write_bytes(b"RIFF-private-alpha-audio")
    alignment_dir.mkdir(parents=True, exist_ok=False)
    alignment_path.write_text("private alpha alignment", encoding="utf-8")
    try:
        with SessionLocal() as db:
            db.add_all([
                Resource(owner_id="stage-alpha", resource_type="character_asset", title=audio_id,
                         payload={"asset_type": "audio"}),
                Resource(owner_id="stage-alpha", resource_type="character_asset", title=alignment_id,
                         payload={"asset_type": "alignment"}),
            ])
            db.commit()

        with TestClient(app) as client:
            alpha_headers = {"Authorization": f"Bearer {alpha_token}"}
            beta_headers = {"Authorization": f"Bearer {beta_token}"}
            assert client.get(f"/api/v1/character-studio/audio/{audio_id}.wav", headers=alpha_headers).status_code == 200
            assert client.get(f"/api/v1/character-studio/alignment/{alignment_id}.TextGrid", headers=alpha_headers).status_code == 200
            assert client.get(f"/api/v1/character-studio/audio/{audio_id}.wav", headers=beta_headers).status_code == 404
            assert client.get(f"/api/v1/character-studio/alignment/{alignment_id}.TextGrid", headers=beta_headers).status_code == 404
    finally:
        audio_path.unlink(missing_ok=True)
        if alignment_path.exists():
            alignment_path.unlink()
        if alignment_dir.exists():
            alignment_dir.rmdir()



def test_every_api_route_has_an_explicit_authentication_boundary():
    from fastapi.routing import APIRoute
    from app.security import require_local_access

    public_security_boundaries = {
        ("/api/v1/auth/principals", "POST"),  # checks the master provisioning credential itself
        ("/api/v1/auth/principals", "GET"),  # master-only account administration
        ("/api/v1/auth/principals/{handle}/status", "PATCH"),  # master-only account lifecycle control
        ("/api/v1/security/admin-audit", "GET"),  # master-only cross-principal audit view
        ("/api/v1/security/operations", "GET"),  # master-only operational control-plane snapshot
        ("/api/v1/academy/courses/catalog/seed", "POST"),  # master-only shared catalogue maintenance
        ("/api/v1/auth/tokens/rotate", "POST"),  # reissues a principal token using the master credential
        ("/api/v1/integrations/github/callback", "GET"),  # one-time signed OAuth state
        ("/api/v1/integrations/{provider}/callback", "GET"),  # one-time signed OAuth state
        ("/api/v1/payments/razorpay/webhook", "POST"),  # provider HMAC signature
    }

    def dependency_calls(dependant):
        calls = {item.call for item in dependant.dependencies}
        for item in dependant.dependencies:
            calls.update(dependency_calls(item))
        return calls

    missing = []
    for route in app.routes:
        if not isinstance(route, APIRoute) or not route.path.startswith("/api/v1/"):
            continue
        for method in route.methods or set():
            if method in {"HEAD", "OPTIONS"}:
                continue
            if (route.path, method) in public_security_boundaries:
                continue
            if require_local_access not in dependency_calls(route.dependant):
                missing.append(f"{method} {route.path}")
    assert missing == [], f"API routes missing principal authentication: {missing}"


def test_oauth_callback_persists_credentials_only_for_initiating_principal(monkeypatch):
    from urllib.parse import urlparse, parse_qs
    from cryptography.fernet import Fernet
    import app.integrations as integrations

    class FakeResponse:
        def __init__(self, payload=None, headers=None):
            self._payload = payload or {}
            self.headers = headers or {}
        def raise_for_status(self):
            return None
        def json(self):
            return self._payload

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    monkeypatch.setattr(settings, "github_client_id", "github-client")
    monkeypatch.setattr(settings, "github_client_secret", "github-secret")
    monkeypatch.setattr(settings, "github_redirect_uri", "https://api.example.test/api/v1/integrations/github/callback")
    monkeypatch.setattr(settings, "github_success_url", "https://app.example.test/?connected=github")
    monkeypatch.setattr(settings, "oauth_state_secret", "O" * 48)
    monkeypatch.setattr(settings, "token_encryption_key", Fernet.generate_key().decode())
    _seed_principals()
    alpha_token = issue_principal_token("stage-alpha")
    beta_token = issue_principal_token("stage-beta")

    monkeypatch.setattr(integrations.httpx, "post", lambda *args, **kwargs: FakeResponse({
        "access_token": "alpha-github-access-token", "scope": "read:user repo", "token_type": "bearer"
    }))
    monkeypatch.setattr(integrations.httpx, "get", lambda *args, **kwargs: FakeResponse({"login": "alpha-github"}))

    with TestClient(app) as client:
        connect = client.get("/api/v1/integrations/github/connect",
                             headers={"Authorization": f"Bearer {alpha_token}"})
        assert connect.status_code == 200
        state = parse_qs(urlparse(connect.json()["authorization_url"]).query)["state"][0]

        # OAuth provider redirects do not carry the Companion bearer token.
        callback = client.get("/api/v1/integrations/github/callback",
                              params={"code": "provider-code", "state": state},
                              follow_redirects=False)
        assert callback.status_code == 303

        alpha_status = client.get("/api/v1/integrations/github/status",
                                  headers={"Authorization": f"Bearer {alpha_token}"})
        beta_status = client.get("/api/v1/integrations/github/status",
                                 headers={"Authorization": f"Bearer {beta_token}"})
        assert alpha_status.status_code == beta_status.status_code == 200
        assert alpha_status.json()["connected"] is True
        assert alpha_status.json()["account"] == "alpha-github"
        assert beta_status.json()["connected"] is False


def test_principal_provisioning_requires_master_credential(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    body = {"handle": "new-learner", "display_name": "New Learner"}
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/principals", json=body).status_code == 403
        assert client.post("/api/v1/auth/principals", json=body,
                           headers={"Authorization": "Bearer wrong"}).status_code == 403
        created = client.post("/api/v1/auth/principals", json=body,
                              headers={"Authorization": f"Bearer {'M' * 48}"})
        assert created.status_code == 201
        result = created.json()
        assert result["user_id"] and result["access_token"]
        status = client.get("/api/v1/status",
                            headers={"Authorization": f"Bearer {result['access_token']}"})
        assert status.status_code == 200


def test_speech_routes_register_generated_files_to_the_requesting_tenant(monkeypatch):
    import uuid
    from app.character_studio import service
    from app.models import Resource

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    alpha_token = issue_principal_token("stage-alpha")
    beta_token = issue_principal_token("stage-beta")
    created_files = []

    def fake_speech(_text, _character, _language=None):
        asset_id = str(uuid.uuid4())
        path = service.AUDIO_DIR / f"{asset_id}.wav"
        path.write_bytes(b"RIFF-tenant-audio")
        created_files.append(path)
        return {"audio_id": asset_id, "audio_url": f"/api/v1/character-studio/audio/{asset_id}.wav",
                "engine": "test", "duration_ms": 1000, "visemes": [], "alignment_mode": "test"}

    monkeypatch.setattr(service, "synthesize_speech", fake_speech)
    monkeypatch.setattr("app.services.make_chat_reply", lambda _db, _message: {
        "reply": "A concise tutor response.", "intent": "learning"
    })

    try:
        with TestClient(app) as client:
            headers = {"Authorization": f"Bearer {alpha_token}"}
            beta_headers = {"Authorization": f"Bearer {beta_token}"}
            character = client.post("/api/v1/character-studio/characters",
                                    headers=headers, json={"name": "Alpha Character"})
            assert character.status_code == 200
            character_id = character.json()["id"]

            spoken = client.post("/api/v1/character-studio/avatar/speak", headers=headers,
                                 json={"character_id": character_id, "text": "Hello"})
            tutor = client.post("/api/v1/character-studio/tutor/respond", headers=headers,
                                json={"character_id": character_id, "message": "Explain arrays", "speak": True})
            assert spoken.status_code == tutor.status_code == 200
            audio_ids = [spoken.json()["audio_id"], tutor.json()["speech"]["audio_id"]]

            with SessionLocal() as db:
                rows = db.query(Resource).filter(Resource.resource_type == "character_asset").all()
                registered = {row.title: row.owner_id for row in rows}
            assert all(registered[item] == "stage-alpha" for item in audio_ids)

            for audio_id in audio_ids:
                assert client.get(f"/api/v1/character-studio/audio/{audio_id}.wav", headers=headers).status_code == 200
                assert client.get(f"/api/v1/character-studio/audio/{audio_id}.wav", headers=beta_headers).status_code == 404
    finally:
        for path in created_files:
            path.unlink(missing_ok=True)


def test_weak_or_reused_master_credentials_fail_closed(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "weak-master")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    with TestClient(app) as client:
        response = client.get("/api/v1/status", headers={"Authorization": "Bearer weak-master"})
        assert response.status_code == 503

    monkeypatch.setattr(settings, "api_token", "S" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    with TestClient(app) as client:
        response = client.get("/api/v1/status", headers={"Authorization": f"Bearer {'S' * 48}"})
        assert response.status_code == 503


def test_child_rows_remain_isolated_when_session_principal_changes():
    from app.models import Conversation, Message, Workflow, WorkflowStep

    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="child-alpha", handle="child-alpha", display_name="Child Alpha"),
            UserIdentity(id="child-beta", handle="child-beta", display_name="Child Beta"),
        ])
        db.commit()
        alpha_conversation = Conversation(owner_id="child-alpha", title="Alpha private conversation")
        beta_conversation = Conversation(owner_id="child-beta", title="Beta private conversation")
        alpha_workflow = Workflow(owner_id="child-alpha", title="Alpha workflow", objective="Private objective")
        beta_workflow = Workflow(owner_id="child-beta", title="Beta workflow", objective="Private objective")
        db.add_all([alpha_conversation, beta_conversation, alpha_workflow, beta_workflow])
        db.commit()
        alpha_message = Message(conversation_id=alpha_conversation.id, role="user", content="Alpha private message")
        beta_message = Message(conversation_id=beta_conversation.id, role="user", content="Beta private message")
        alpha_step = WorkflowStep(workflow_id=alpha_workflow.id, sequence=1, agent_key="tutor", instruction="Alpha private step")
        beta_step = WorkflowStep(workflow_id=beta_workflow.id, sequence=1, agent_key="tutor", instruction="Beta private step")
        db.add_all([alpha_message, beta_message, alpha_step, beta_step])
        db.commit()
        alpha_message_id, alpha_step_id = alpha_message.id, alpha_step.id

    with SessionLocal() as db:
        db.info["principal_id"] = "child-alpha"
        assert db.get(Message, alpha_message_id).content == "Alpha private message"
        assert db.get(WorkflowStep, alpha_step_id).instruction == "Alpha private step"
        db.info["principal_id"] = "child-beta"
        assert db.get(Message, alpha_message_id) is None
        assert db.get(WorkflowStep, alpha_step_id) is None


def test_shared_academy_lessons_cannot_be_reordered_by_a_learner(monkeypatch):
    from app.models import Resource

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    token = issue_principal_token("stage-alpha")

    # Run migrations/startup first, then create the ownerless catalogue fixture.
    # Otherwise the legacy backfill migration correctly adopts pre-existing
    # ownerless rows into the legacy local principal.
    with TestClient(app) as client:
        with SessionLocal() as db:
            course = Resource(owner_id=None, resource_type="course", title="Shared reorder course", payload={})
            db.add(course)
            db.flush()
            shared = Resource(owner_id=None, resource_type="lesson", title="Immutable shared lesson",
                              payload={"course_id": course.id, "order": 0})
            personal = Resource(owner_id="stage-alpha", resource_type="lesson", title="Alpha private lesson",
                                payload={"course_id": course.id, "order": 1})
            db.add_all([shared, personal])
            db.commit()
            course_id, shared_id, personal_id = course.id, shared.id, personal.id

        headers = {"Authorization": f"Bearer {token}"}
        response = client.post(f"/api/v1/academy/courses/{course_id}/lessons/reorder",
                               headers=headers, json={"lesson_ids": [personal_id]})
        assert response.status_code == 200, response.text
        rejected = client.post(f"/api/v1/academy/courses/{course_id}/lessons/reorder",
                               headers=headers, json={"lesson_ids": [shared_id, personal_id]})
        assert rejected.status_code == 409

    with SessionLocal() as db:
        shared_after = db.get(Resource, shared_id)
        personal_after = db.get(Resource, personal_id)
        assert shared_after.payload["order"] == 0
        assert personal_after.payload["order"] == 1


def test_public_payment_webhook_rejects_missing_or_invalid_provider_signature(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "W" * 48)
    with TestClient(app) as client:
        missing = client.post("/api/v1/payments/razorpay/webhook",
                              content=b'{"event":"payment.captured"}',
                              headers={"X-Razorpay-Event-Id": "evt-missing-signature"})
        invalid = client.post("/api/v1/payments/razorpay/webhook",
                              content=b'{"event":"payment.captured"}',
                              headers={"X-Razorpay-Event-Id": "evt-invalid-signature",
                                       "X-Razorpay-Signature": "0" * 64})
        assert missing.status_code == 400
        assert invalid.status_code == 400


def test_child_inserts_cannot_reference_another_principals_parent():
    from app.models import Conversation, Message, Workflow, WorkflowStep

    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="parent-alpha", handle="parent-alpha", display_name="Parent Alpha"),
            UserIdentity(id="parent-beta", handle="parent-beta", display_name="Parent Beta"),
        ])
        db.commit()
        beta_conversation = Conversation(owner_id="parent-beta", title="Beta conversation")
        beta_workflow = Workflow(owner_id="parent-beta", title="Beta workflow", objective="Private")
        db.add_all([beta_conversation, beta_workflow])
        db.commit()
        foreign_conversation_id, foreign_workflow_id = beta_conversation.id, beta_workflow.id

    with SessionLocal() as db:
        db.info["principal_id"] = "parent-alpha"
        db.add(Message(conversation_id=foreign_conversation_id, role="user", content="Injected message"))
        with pytest.raises(PermissionError, match="active principal's conversations"):
            db.commit()
        db.rollback()

        db.add(WorkflowStep(workflow_id=foreign_workflow_id, sequence=1,
                            agent_key="tutor", instruction="Injected workflow step"))
        with pytest.raises(PermissionError, match="active principal's workflows"):
            db.commit()
        db.rollback()


def test_intelligence_context_isolated_across_principals(monkeypatch):
    from app.models import Conversation, Resource, Workflow

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    with SessionLocal() as db:
        db.add_all([
            Resource(owner_id="stage-alpha", resource_type="project", title="Alpha private project", payload={}),
            Resource(owner_id="stage-beta", resource_type="project", title="Beta private project", payload={}),
            Conversation(owner_id="stage-alpha", title="Alpha private conversation"),
            Conversation(owner_id="stage-beta", title="Beta private conversation"),
            Workflow(owner_id="stage-alpha", title="Alpha private workflow", objective="Alpha only"),
            Workflow(owner_id="stage-beta", title="Beta private workflow", objective="Beta only"),
        ])
        db.commit()

    alpha = {"Authorization": f"Bearer {issue_principal_token('stage-alpha')}"}
    beta = {"Authorization": f"Bearer {issue_principal_token('stage-beta')}"}
    with TestClient(app) as client:
        alpha_context = client.get("/api/v1/intelligence/context", headers=alpha)
        beta_context = client.get("/api/v1/intelligence/context", headers=beta)
        assert alpha_context.status_code == beta_context.status_code == 200
        for context, own, foreign in [
            (alpha_context.json(), "Alpha", "Beta"),
            (beta_context.json(), "Beta", "Alpha"),
        ]:
            assert any(item["content"] == f"{own}-only memory" for item in context["memories"])
            assert all(item["content"] != f"{foreign}-only memory" for item in context["memories"])
            assert any(item["title"] == f"{own} private project" for item in context["work_items"])
            assert all(item["title"] != f"{foreign} private project" for item in context["work_items"])
            assert any(item["title"] == f"{own} private conversation" for item in context["recent_conversations"])
            assert all(item["title"] != f"{foreign} private conversation" for item in context["recent_conversations"])
            assert any(item["title"] == f"{own} private workflow" for item in context["recent_workflows"])
            assert all(item["title"] != f"{foreign} private workflow" for item in context["recent_workflows"])


def test_notification_idempotency_keys_are_namespaced_by_principal(monkeypatch):
    from datetime import datetime, timedelta, timezone

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    alpha = {"Authorization": f"Bearer {issue_principal_token('stage-alpha')}"}
    beta = {"Authorization": f"Bearer {issue_principal_token('stage-beta')}"}
    scheduled_at = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    payload = {
        "title": "Private reminder",
        "message": "Keep this reminder in its owner's account.",
        "category": "reminder",
        "scheduled_at": scheduled_at,
        "idempotency_key": "same-client-key-123",
    }
    with TestClient(app) as client:
        first = client.post("/api/v1/proactive/notifications", headers=alpha, json=payload)
        alpha_replay = client.post("/api/v1/proactive/notifications", headers=alpha, json=payload)
        beta_create = client.post("/api/v1/proactive/notifications", headers=beta, json=payload)
        assert first.status_code == beta_create.status_code == 201
        assert alpha_replay.json()["id"] == first.json()["id"]
        assert alpha_replay.json()["idempotent"] is True
        assert beta_create.json()["id"] != first.json()["id"]
        assert beta_create.json()["idempotent"] is False
        alpha_rows = client.get("/api/v1/proactive/notifications", headers=alpha).json()
        beta_rows = client.get("/api/v1/proactive/notifications", headers=beta).json()
        assert [row["id"] for row in alpha_rows] == [first.json()["id"]]
        assert [row["id"] for row in beta_rows] == [beta_create.json()["id"]]


def test_tenant_cannot_forge_owner_id_or_attach_refund_to_foreign_payment():
    from app.models import PaymentRefundRequest, Resource
    _seed_principals()

    with SessionLocal() as db:
        foreign_payment = Resource(
            owner_id="stage-beta", resource_type="payment", title="Beta payment",
            payload={"payment_id": "provider-payment-beta"},
        )
        db.add(foreign_payment)
        db.commit()
        foreign_payment_id = foreign_payment.id

    with SessionLocal() as db:
        db.info["principal_id"] = "stage-alpha"
        db.add(Resource(
            owner_id="stage-beta", resource_type="private_note",
            title="Forged owner row", payload={},
        ))
        with pytest.raises(PermissionError, match="active principal"):
            db.commit()
        db.rollback()

        db.add(PaymentRefundRequest(
            owner_id="stage-alpha", payment_resource_id=foreign_payment_id,
            payment_id="provider-payment-beta", idempotency_key="cross-tenant-refund",
            amount_minor=100, status="requested",
        ))
        with pytest.raises(PermissionError, match="payments owned by the active principal"):
            db.commit()
        db.rollback()


def test_refund_child_cannot_reference_another_principals_payment():
    from app.models import PaymentRefundRequest, Resource

    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="refund-parent-alpha", handle="refund-parent-alpha", display_name="Refund Parent Alpha"),
            UserIdentity(id="refund-parent-beta", handle="refund-parent-beta", display_name="Refund Parent Beta"),
        ])
        db.commit()
        foreign_payment = Resource(
            owner_id="refund-parent-beta", resource_type="payment",
            title="Beta payment", payload={"payment_id": "provider-beta"},
        )
        db.add(foreign_payment)
        db.commit()
        foreign_payment_id = foreign_payment.id

    with SessionLocal() as db:
        db.info["principal_id"] = "refund-parent-alpha"
        db.add(PaymentRefundRequest(
            owner_id="refund-parent-alpha", payment_resource_id=foreign_payment_id,
            payment_id="provider-beta", idempotency_key="cross-tenant-refund",
            amount_minor=100, status="requested",
        ))
        with pytest.raises(PermissionError, match="Refunds can only reference payments"):
            db.commit()
        db.rollback()
