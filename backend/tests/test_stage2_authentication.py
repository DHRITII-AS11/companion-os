"""Production-like authentication and tenant-isolation regression tests."""
import pytest
from fastapi.testclient import TestClient
from fastapi import HTTPException

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import Memory, UserIdentity
from app.security import issue_principal_token, verify_principal_token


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


def test_master_api_token_maps_only_to_legacy_local_principal(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    _seed_principals()
    with TestClient(app) as client:
        response = client.get("/api/v1/memory", headers={"Authorization": f"Bearer {'M' * 48}"})
        assert response.status_code == 200
        assert [item["content"] for item in response.json()] == ["Legacy local memory"]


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
