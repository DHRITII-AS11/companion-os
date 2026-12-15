"""Stage 4 regression coverage for Companion, voice, avatar assets and Creator Studio."""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import Resource, UserIdentity
from app.security import issue_principal_token


def _other_principal_token(monkeypatch):
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    with SessionLocal() as db:
        if db.get(UserIdentity, "stage4-other") is None:
            db.add(UserIdentity(
                id="stage4-other",
                handle="stage4-other",
                display_name="Stage 4 Other Principal",
            ))
            db.commit()
    return issue_principal_token("stage4-other")


def test_character_profile_versions_and_timeline_are_persistent():
    with TestClient(app) as client:
        created = client.post("/api/v1/character-studio/characters", json={
            "name": "Mira",
            "style": "anime",
            "personality": "friendly_tutor",
            "language": "en-IN",
        })
        assert created.status_code == 200
        character_id = created.json()["id"]

        updated = client.patch(
            f"/api/v1/character-studio/characters/{character_id}",
            json={"name": "Mira Two", "style": "cartoon"},
        )
        assert updated.status_code == 200
        assert updated.json()["version"] == 2
        assert updated.json()["name"] == "Mira Two"

        versions = client.get(
            f"/api/v1/character-studio/characters/{character_id}/versions"
        )
        assert versions.status_code == 200
        assert len(versions.json()) == 1

        restored = client.post(
            f"/api/v1/character-studio/characters/{character_id}/versions/restore/0",
            json={},
        )
        assert restored.status_code == 200
        assert restored.json()["name"] == "Mira"
        assert restored.json()["style"] == "anime"
        assert restored.json()["version"] == 3


def test_character_profile_and_private_audio_assets_are_principal_scoped(monkeypatch):
    token = _other_principal_token(monkeypatch)
    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={
            "name": "Private Character",
        }).json()
        audio_id = "12345678-1234-4234-8234-123456789abc"
        with SessionLocal() as db:
            db.add(Resource(
                owner_id="local",
                resource_type="character_asset",
                title=audio_id,
                payload={"asset_type": "audio", "character_id": character["id"]},
            ))
            db.commit()

        headers = {"Authorization": f"Bearer {token}"}
        assert client.get(
            f"/api/v1/character-studio/characters/{character['id']}",
            headers=headers,
        ).status_code == 404
        assert client.get(
            f"/api/v1/character-studio/characters/{character['id']}/portrait.svg",
            headers=headers,
        ).status_code == 404
        assert client.get(
            f"/api/v1/character-studio/audio/{audio_id}.wav",
            headers=headers,
        ).status_code == 404


def test_character_speech_api_reports_browser_fallback_without_fake_audio(monkeypatch):
    from app.character_studio import service

    monkeypatch.setattr(service, "synthesize_speech", lambda *_args, **_kwargs: {
        "audio_id": None,
        "audio_url": None,
        "engine": "browser",
        "duration_ms": 1200,
        "visemes": [],
        "alignment_mode": "estimated",
        "warning": None,
        "browser_speech_fallback": True,
    })
    with TestClient(app) as client:
        character = client.post(
            "/api/v1/character-studio/characters",
            json={"name": "Voice Test"},
        ).json()
        response = client.post("/api/v1/character-studio/avatar/speak", json={
            "character_id": character["id"],
            "text": "Test the browser speech fallback.",
        })
        assert response.status_code == 200
        assert response.json()["engine"] == "browser"
        assert response.json()["browser_speech_fallback"] is True
        assert response.json()["audio_url"] is None


def test_instagram_publication_rejects_insecure_or_private_media_urls(monkeypatch):
    import app.productivity as productivity

    published = []
    monkeypatch.setattr(
        productivity,
        "publish_instagram_image",
        lambda _db, _caption, url: published.append(url) or {"media_id": "test-media"},
    )
    with TestClient(app) as client:
        draft = client.post("/api/v1/productivity/creator/drafts", json={
            "title": "Instagram image",
            "platform": "Instagram",
            "body": "A reviewed image caption for a technical project update.",
        }).json()
        client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",
            json={"state": "review"},
        )
        client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",
            json={"state": "ready", "notes": "Caption and image checked."},
        )

        insecure = client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-instagram",
            json={"confirm_publish": True, "image_url": "http://images.example.com/post.jpg"},
        )
        private_host = client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-instagram",
            json={"confirm_publish": True, "image_url": "https://127.0.0.1/post.jpg"},
        )
        assert insecure.status_code == 422
        assert private_host.status_code == 422
        assert published == []

        valid = client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-instagram",
            json={"confirm_publish": True, "image_url": "https://cdn.example.com/post.jpg"},
        )
        assert valid.status_code == 200
        assert published == ["https://cdn.example.com/post.jpg"]


def test_instagram_rejects_malformed_urls_without_server_error(monkeypatch):
    import app.productivity as productivity

    with TestClient(app) as client:
        draft = client.post("/api/v1/productivity/creator/drafts", json={
            "title": "Malformed URL test",
            "platform": "Instagram",
            "body": "A valid caption with enough words for editorial review.",
        }).json()
        client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",
            json={"state": "review"},
        )
        client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",
            json={"state": "ready", "notes": "Caption checked."},
        )
        response = client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-instagram",
            json={"confirm_publish": True, "image_url": "https://[invalid-host/post.jpg"},
        )
        assert response.status_code == 422


def test_youtube_upload_validates_metadata_before_provider_side_effect(monkeypatch):
    import app.productivity as productivity

    uploads = []
    monkeypatch.setattr(
        productivity,
        "publish_youtube_video",
        lambda *_args: uploads.append(True) or {"video_id": "test-video"},
    )
    with TestClient(app) as client:
        draft = client.post("/api/v1/productivity/creator/drafts", json={
            "title": "YouTube metadata validation",
            "platform": "YouTube",
            "body": "A reviewed technical video about API reliability and safe retries.",
        }).json()
        client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",
            json={"state": "review"},
        )
        client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",
            json={"state": "ready", "notes": "Title, description and video reviewed."},
        )
        video = ("demo.mp4", bytes([0, 0, 0, 24]) + b"ftypmp42fake-video", "video/mp4")
        long_title = client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-youtube",
            data={"title": "x" * 101, "description": "Description", "privacy_status": "private", "confirm_publish": "true"},
            files={"file": video},
        )
        invalid_privacy = client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-youtube",
            data={"title": "Valid title", "description": "Description", "privacy_status": "everyone", "confirm_publish": "true"},
            files={"file": video},
        )
        assert long_title.status_code == 422
        assert invalid_privacy.status_code == 422
        assert uploads == []

        valid = client.post(
            f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-youtube",
            data={"title": "Valid title", "description": "Description", "privacy_status": "unlisted", "confirm_publish": "true"},
            files={"file": video},
        )
        assert valid.status_code == 200
        assert uploads == [True]


def test_feed_parser_streams_with_a_hard_size_limit_and_rejects_dtd(monkeypatch):
    from contextlib import AbstractContextManager
    from app import intelligence

    class FakeResponse(AbstractContextManager):
        def __init__(self, chunks, url="https://github.blog/feed/"):
            import httpx
            self._chunks = chunks
            self.url = httpx.URL(url)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def raise_for_status(self):
            return None

        def iter_bytes(self):
            yield from self._chunks

    feed = {"name": "GitHub Blog", "url": "https://github.blog/feed/", "hosts": {"github.blog"}}
    xml = (
        b"<rss><channel><item><title>Python tooling update</title>"
        b"<description>New developer tools</description>"
        b"<link>https://github.blog/posts/python-tools/</link>"
        b"<pubDate>Mon, 14 Dec 2026 00:00:00 GMT</pubDate>"
        b"</item></channel></rss>"
    )
    monkeypatch.setattr(intelligence.httpx, "stream", lambda *_args, **_kwargs: FakeResponse([xml]))
    assert len(intelligence.fetch_feed(feed)) == 1

    monkeypatch.setattr(
        intelligence.httpx,
        "stream",
        lambda *_args, **_kwargs: FakeResponse([b"<rss>", b"x" * (intelligence.MAX_FEED_BYTES + 1)]),
    )
    with pytest.raises(ValueError, match="size limit"):
        intelligence.fetch_feed(feed)

    dtd = b'<!DOCTYPE rss [<!ENTITY x "expanded">]><rss><channel /></rss>'
    monkeypatch.setattr(intelligence.httpx, "stream", lambda *_args, **_kwargs: FakeResponse([dtd]))
    with pytest.raises(ValueError, match="DTD"):
        intelligence.fetch_feed(feed)


def test_video_project_timeline_history_and_render_job_are_owner_scoped(monkeypatch):
    from app.character_studio import service

    queued = []
    monkeypatch.setattr(
        service,
        "run_render_job",
        lambda job_id, owner_id: queued.append((job_id, owner_id)),
    )
    token = _other_principal_token(monkeypatch)
    with TestClient(app) as client:
        character = client.post(
            "/api/v1/character-studio/characters",
            json={"name": "Timeline Character"},
        ).json()
        project = client.post("/api/v1/character-studio/projects", json={
            "title": "Timeline Acceptance",
            "script": "Mira: [emotion=happy] Hello from the companion studio.",
            "character_ids": [character["id"]],
        })
        assert project.status_code == 200
        project_id = project.json()["id"]
        original = project.json()["timeline"]
        edited_clips = [dict(clip, text="Updated dialogue for the rendered scene.") for clip in original["clips"]]
        updated = client.patch(
            f"/api/v1/character-studio/projects/{project_id}/timeline",
            json={"timeline": {"clips": edited_clips, "version": original["version"]}},
        )
        assert updated.status_code == 200
        assert updated.json()["timeline"]["clips"][0]["text"] == "Updated dialogue for the rendered scene."

        versions = client.get(
            f"/api/v1/character-studio/projects/{project_id}/timeline/versions"
        )
        assert versions.status_code == 200 and len(versions.json()) == 1
        restored = client.post(
            f"/api/v1/character-studio/projects/{project_id}/timeline/restore/0",
            json={},
        )
        assert restored.status_code == 200
        assert restored.json()["timeline"]["clips"][0]["text"] == original["clips"][0]["text"]

        job = client.post(
            f"/api/v1/character-studio/projects/{project_id}/render/jobs",
            json={"width": 640, "height": 360, "fps": 25, "render_mode": "portrait"},
        )
        assert job.status_code == 200
        job_id = job.json()["job_id"]
        assert queued == [(job_id, "local")]

        with SessionLocal() as db:
            stored_job = db.get(Resource, job_id)
            assert stored_job.owner_id == "local"

        headers = {"Authorization": f"Bearer {token}"}
        assert client.get(
            f"/api/v1/character-studio/render/jobs/{job_id}",
            headers=headers,
        ).status_code == 404
        assert client.post(
            f"/api/v1/character-studio/render/jobs/{job_id}/retry",
            headers=headers,
        ).status_code == 404
        assert client.get(
            f"/api/v1/character-studio/projects/{project_id}",
            headers=headers,
        ).status_code == 404


def test_voice_speech_request_rejects_empty_and_overlong_transcripts():
    with TestClient(app) as client:
        created = client.post("/api/v1/character-studio/characters", json={"name": "Voice Validation"})
        assert created.status_code == 200
        character_id = created.json()["id"]
        empty = client.post("/api/v1/character-studio/avatar/speak", json={"character_id": character_id, "text": ""})
        assert empty.status_code == 422
        overlong = client.post("/api/v1/character-studio/avatar/speak", json={"character_id": character_id, "text": "x" * 12001})
        assert overlong.status_code == 422


def test_voice_speech_asset_is_registered_and_downloadable(monkeypatch, tmp_path):
    import wave
    from app.character_studio import service
    audio_root = tmp_path / "audio"
    audio_root.mkdir()
    monkeypatch.setattr(service, "AUDIO_DIR", audio_root)
    audio_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    def fake_synthesize(*_args, **_kwargs):
        path = audio_root / f"{audio_id}.wav"
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(16000); wav.writeframes(b"\\x00\\x00" * 160)
        return {"audio_id": audio_id, "audio_url": f"/api/v1/character-studio/audio/{audio_id}.wav", "engine": "test", "duration_ms": 10, "visemes": [], "alignment_mode": "estimated", "warning": None, "browser_speech_fallback": False}
    monkeypatch.setattr(service, "synthesize_speech", fake_synthesize)
    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={"name": "Voice Asset"}).json()
        spoken = client.post("/api/v1/character-studio/avatar/speak", json={"character_id": character["id"], "text": "Hello."})
        assert spoken.status_code == 200
        assert spoken.json()["audio_id"] == audio_id
        assert client.get(f"/api/v1/character-studio/audio/{audio_id}.wav").status_code == 200


def test_voice_speech_request_rejects_empty_and_overlong_transcripts():
    with TestClient(app) as client:
        created = client.post("/api/v1/character-studio/characters", json={"name": "Voice Validation"})
        assert created.status_code == 200
        character_id = created.json()["id"]
        empty = client.post("/api/v1/character-studio/avatar/speak", json={"character_id": character_id, "text": ""})
        assert empty.status_code == 422
        overlong = client.post("/api/v1/character-studio/avatar/speak", json={"character_id": character_id, "text": "x" * 12001})
        assert overlong.status_code == 422


def test_voice_speech_asset_is_registered_and_downloadable(monkeypatch, tmp_path):
    import wave
    from app.character_studio import service
    audio_root = tmp_path / "audio"
    audio_root.mkdir()
    monkeypatch.setattr(service, "AUDIO_DIR", audio_root)
    audio_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    def fake_synthesize(*_args, **_kwargs):
        path = audio_root / f"{audio_id}.wav"
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(16000); wav.writeframes(b"\\x00\\x00" * 160)
        return {"audio_id": audio_id, "audio_url": f"/api/v1/character-studio/audio/{audio_id}.wav", "engine": "test", "duration_ms": 10, "visemes": [], "alignment_mode": "estimated", "warning": None, "browser_speech_fallback": False}
    monkeypatch.setattr(service, "synthesize_speech", fake_synthesize)
    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={"name": "Voice Asset"}).json()
        spoken = client.post("/api/v1/character-studio/avatar/speak", json={"character_id": character["id"], "text": "Hello."})
        assert spoken.status_code == 200
        assert spoken.json()["audio_id"] == audio_id
        assert client.get(f"/api/v1/character-studio/audio/{audio_id}.wav").status_code == 200
