from datetime import datetime, timezone
import xml.etree.ElementTree as ET

import pytest

from app import intelligence
from app.character_studio import service as character_service


def test_feed_text_normalizes_real_whitespace():
    node = ET.fromstring("<item><description>Python\n   releases\tnew tooling</description></item>")
    assert intelligence._text(node, "description") == "Python releases new tooling"


def test_feed_topic_classification_is_transparent_and_multi_label():
    topics = intelligence.classify_topics(
        "Docker and Python security updates",
        "A developer platform release with container security improvements",
    )
    assert "programming" in topics
    assert "cloud_devops" in topics
    assert "cybersecurity" in topics


def test_ranked_feed_items_include_topic_and_freshness_metadata():
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    items = intelligence.rank_and_dedupe([
        {
            "title": "Python developer tools",
            "summary": "A software engineering update",
            "url": "https://github.blog/posts/python-tools/?utm_source=feed",
            "source": "GitHub Blog",
            "published_at": "2026-12-05T12:00:00+00:00",
        }
    ], now)
    assert len(items) == 1
    assert items[0]["url"] == "https://github.blog/posts/python-tools"
    assert items[0]["freshness"] == "fresh"
    assert "programming" in items[0]["topics"]
    assert items[0]["verification_status"] == "source-not-independently-verified"


@pytest.mark.parametrize(
    ("engine", "expected"),
    [("piper", "Piper was explicitly selected"), ("espeak", "eSpeak was explicitly selected")],
)
def test_explicit_missing_tts_engine_reports_browser_fallback(monkeypatch, tmp_path, engine, expected):
    monkeypatch.setattr(character_service, "AUDIO_DIR", tmp_path)
    monkeypatch.setattr(character_service.shutil, "which", lambda _name: None)
    monkeypatch.delenv("COMPANION_PIPER_MODEL", raising=False)
    result = character_service.synthesize_speech(
        "A short voice fallback check.",
        {"language": "en-IN", "voice": {"engine": engine, "speed": 1.0, "pitch": 1.0}},
    )
    assert result["engine"] == "browser"
    assert result["browser_speech_fallback"] is True
    assert expected in result["warning"]
    assert result["duration_ms"] > 0
