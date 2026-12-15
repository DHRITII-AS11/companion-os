from app.services import classify_intent, extract_entities, generate_lesson, generate_daily_items, build_mission_plan

def test_intent_classification():
    assert classify_intent("teach me binary search") == "learning"
    assert classify_intent("debug this API") == "engineering"
    assert classify_intent("write a LinkedIn post") == "creator"
    assert classify_intent("prepare for internship") == "career"

def test_entity_extraction():
    assert "Python" in extract_entities("I am learning Python and React")

def test_lesson_contract():
    lesson=generate_lesson("DSA","Binary Search")
    assert lesson["title"]=="Binary Search" and len(lesson["practice"])>=2

def test_daily_feed_is_finite_and_balanced():
    items=generate_daily_items("2026-12-05")
    assert len(items)==12 and len({x["category"] for x in items})==12

def test_mission_sequence():
    plan=build_mission_plan("Learn binary search","learn binary search","guided")
    assert [x["sequence"] for x in plan]==[1,2,3]
    assert plan[0]["agent"]=="tutor"


def test_agent_workflow_generates_structured_artifacts_not_completion_claims():
    from app.services import execute_agent_step
    lesson = execute_agent_step("tutor", "Create a learning outline", "Learn Python functions", [])
    assert lesson["artifact"]["type"] == "learning_plan"
    assert len(lesson["artifact"]["sequence"]) >= 4
    review = execute_agent_step("reviewer", "Review outputs", "Build an API", [lesson])
    assert review["artifact"]["decision"] == "needs_user_evidence"
    assert "no code" in review["artifact"]["review_scope"]

def test_adaptive_tutor_feedback_checks_evidence_without_claiming_correctness():
    from app.services import adaptive_tutor_feedback
    feedback = adaptive_tutor_feedback({"id": 4}, "solve", "I chose this approach because it is efficient. For example, the input is sorted and output is found. However, edge cases need a test and I verified the result.")
    assert feedback["verdict"] == "evidence_checklist_satisfied"
    assert feedback["coaching_mode"] == "deterministic-evidence-checklist"
    assert "not an LLM tutor" in feedback["limitation"]

def test_integration_crypto_and_provider_signature_helpers(monkeypatch):
    from cryptography.fernet import Fernet
    from app.config import settings
    from app.integrations import encrypt_token, decrypt_token, verify_razorpay_signature
    monkeypatch.setattr(settings, "token_encryption_key", Fernet.generate_key().decode())
    cipher = encrypt_token("gho_example_token")
    assert cipher != "gho_example_token"
    assert decrypt_token(cipher) == "gho_example_token"
    monkeypatch.setattr(settings, "razorpay_key_secret", "test_secret")
    import hashlib, hmac
    signature = hmac.new(b"test_secret", b"order_123|pay_123", hashlib.sha256).hexdigest()
    assert verify_razorpay_signature("order_123", "pay_123", signature)
    assert not verify_razorpay_signature("order_123", "pay_123", "0" * 64)

def test_agent_tool_registry_is_capability_allowlisted():
    from app.agent_tools import AGENT_TOOL_ALLOWLIST
    assert "analytics.growth" in AGENT_TOOL_ALLOWLIST["research"]
    assert "resource.search" in AGENT_TOOL_ALLOWLIST["engineer"]
    assert "payments.create" not in AGENT_TOOL_ALLOWLIST["engineer"]
    assert "shell.execute" not in set().union(*AGENT_TOOL_ALLOWLIST.values())

def test_technology_feed_parser_filters_unapproved_links(monkeypatch):
    import httpx
    from app.intelligence import fetch_feed, FEEDS
    class FakeResponse:
        url = httpx.URL(FEEDS[0]["url"])
        content = b"""<rss><channel><item><title>Official Update</title><description>Release notes</description><link>https://github.blog/example</link><pubDate>Fri, 05 Dec 2026 10:00:00 GMT</pubDate></item><item><title>Unsafe Link</title><link>https://evil.example/story</link></item></channel></rss>"""
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def iter_bytes(self): yield self.content
        def raise_for_status(self): pass
    monkeypatch.setattr("app.intelligence.httpx.stream", lambda *a, **k: FakeResponse())
    items = fetch_feed(FEEDS[0])
    assert len(items) == 1
    assert items[0]["title"] == "Official Update"
    assert items[0]["source_status"] == "live-feed"


def test_sliding_window_rate_limiter_expires_old_requests():
    from app.security import SlidingWindowRateLimiter
    limiter = SlidingWindowRateLimiter(limit=2, window_seconds=10)
    assert limiter.allow("client", now=1)
    assert limiter.allow("client", now=2)
    assert not limiter.allow("client", now=3)
    assert limiter.allow("client", now=12)

def test_production_configuration_fails_closed():
    from types import SimpleNamespace
    from app.security import validate_production_settings
    unsafe = SimpleNamespace(environment="production", api_token="", allowed_origins=["*"],
                            database_url="sqlite:///local.db", github_client_id="",
                            github_client_secret="", oauth_state_secret="", razorpay_key_id="",
                            razorpay_key_secret="", razorpay_webhook_secret="", token_encryption_key="",
                            ai_api_key="", ai_model="", ai_base_url="https://api.example/v1")
    import pytest
    with pytest.raises(RuntimeError, match="API_TOKEN"):
        validate_production_settings(unsafe)
    unsafe.api_token = "x" * 40
    unsafe.principal_token_secret = "P" * 48
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        validate_production_settings(unsafe)
    unsafe.allowed_origins = ["https://app.example.com"]
    with pytest.raises(RuntimeError, match="managed database"):
        validate_production_settings(unsafe)
    unsafe.database_url = "postgresql://user:pass@db.example/app?sslmode=require"
    unsafe.allowed_hosts = ["app.example.com"]
    unsafe.max_request_bytes = 1048576
    unsafe.max_upload_bytes = 12_582_912
    # Keep this lightweight production-settings fixture aligned with the
    # configured guest-trial defaults introduced by the guest foundation.
    unsafe.guest_trial_ttl_seconds = 7200
    unsafe.guest_trial_retention_days = 7
    unsafe.guest_trial_interaction_limit = 20
    unsafe.guest_trial_start_limit = 5
    unsafe.guest_trial_start_window_seconds = 3600
    unsafe.principal_token_ttl_seconds = 86400
    unsafe.rate_limit_requests = 120
    unsafe.rate_limit_window_seconds = 60
    unsafe.scheduler_interval_seconds = 60
    unsafe.scheduler_enabled = True
    unsafe.github_redirect_uri = "https://app.example.com/callback"
    unsafe.github_success_url = "https://app.example.com/connected"
    unsafe.github_client_id = "github-client"
    unsafe.github_client_secret = "github-secret"
    unsafe.oauth_state_secret = "s" * 40
    with pytest.raises(RuntimeError, match="TOKEN_ENCRYPTION_KEY"):
        validate_production_settings(unsafe)
    unsafe.github_client_id = ""
    unsafe.github_client_secret = ""
    unsafe.oauth_state_secret = ""
    unsafe.token_encryption_key = ""
    unsafe.razorpay_key_id = "rzp_live_id"
    unsafe.razorpay_key_secret = "rzp_live_secret"
    unsafe.razorpay_webhook_secret = ""
    with pytest.raises(RuntimeError, match="webhook secret"):
        validate_production_settings(unsafe)


def test_razorpay_webhook_signature_uses_raw_body(monkeypatch):
    import hashlib, hmac
    from app.config import settings
    from app.integrations import verify_razorpay_webhook_signature
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "webhook_secret")
    body = b'{"event":"payment.captured"}'
    signature = hmac.new(b"webhook_secret", body, hashlib.sha256).hexdigest()
    assert verify_razorpay_webhook_signature(body, signature)
    assert not verify_razorpay_webhook_signature(body + b" ", signature)


def test_configured_model_adapter_and_tutor_contract(monkeypatch):
    from app.config import settings
    from app.llm import complete_json
    from app.services import model_tutor_feedback
    monkeypatch.setattr(settings, "ai_api_key", "test-model-key")
    monkeypatch.setattr(settings, "ai_base_url", "https://model.example/v1")
    monkeypatch.setattr(settings, "ai_model", "test-model")
    captured = {}
    class FakeResponse:
        def raise_for_status(self): pass
        def json(self):
            return {"choices":[{"message":{"content":'{"verdict":"developing","feedback":"Add a concrete boundary-case example.","strengths":["You explained the core idea."],"gaps":["Boundary case is missing."],"next_exercise":"Test an empty input.","confidence":"medium"}'}}]}
    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse()
    monkeypatch.setattr("app.llm.httpx.post", fake_post)
    raw = complete_json("system", "user")
    assert raw["verdict"] == "developing"
    assert captured["url"] == "https://model.example/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer test-model-key"
    result = model_tutor_feedback({"id":7,"title":"Binary Search","objective":"Find a target in a sorted array"}, "solve", "I used binary search.")
    assert result["coaching_mode"] == "configured-model"
    assert result["limitation"].startswith("Model-generated coaching is advisory")


def test_model_adapter_rejects_insecure_remote_base_url(monkeypatch):
    import pytest
    from app.config import settings
    from app.llm import complete_json, ModelProviderError
    monkeypatch.setattr(settings, "ai_api_key", "key")
    monkeypatch.setattr(settings, "ai_model", "model")
    monkeypatch.setattr(settings, "ai_base_url", "http://remote.example/v1")
    with pytest.raises(ModelProviderError, match="HTTPS"):
        complete_json("system", "user")


def test_model_agent_generates_typed_artifact_without_claiming_execution(monkeypatch):
    from app.config import settings
    from app.services import execute_agent_step
    monkeypatch.setattr(settings, "ai_api_key", "key")
    monkeypatch.setattr(settings, "ai_model", "model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr("app.llm.complete_json", lambda *args, **kwargs: {"artifact":{"type":"engineering_spec","requirements":["Validate input"],"acceptance_criteria":["Test edge cases"]},"next_action":"Implement and run the acceptance tests."})
    output = execute_agent_step("engineer", "Specify the API", "Build a task API", [])
    assert output["artifact"]["type"] == "engineering_spec"
    assert output["execution_mode"] == "configured-model-artifact"
    assert "external" not in output["artifact"]


def test_model_agent_rejects_wrong_artifact_type(monkeypatch):
    import pytest
    from app.config import settings
    from app.services import execute_agent_step
    monkeypatch.setattr(settings, "ai_api_key", "key")
    monkeypatch.setattr(settings, "ai_model", "model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr("app.llm.complete_json", lambda *args, **kwargs: {"artifact":{"type":"fake_completion"},"next_action":"Done"})
    with pytest.raises(ValueError, match="artifact type contract"):
        execute_agent_step("tutor", "Teach this", "Learn recursion", [])


def test_model_chat_reply_validates_contract_and_carries_memory_context(monkeypatch):
    from app.config import settings
    from app.db import SessionLocal, Base, engine
    from app.models import Memory
    from app.services import model_chat_reply
    monkeypatch.setattr(settings, "ai_api_key", "key")
    monkeypatch.setattr(settings, "ai_model", "model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr("app.llm.complete_json", lambda *args, **kwargs: {"reply":"Let's build this in small verified steps.","intent":"engineering","entities":["Python"],"suggested_actions":["Define acceptance criteria"]})
    with SessionLocal() as db:
        db.add(Memory(category="skill", content="The user is learning Python", importance=5, tags=["python"]))
        db.commit()
        result = model_chat_reply(db, "Help me build a Python API", [{"role":"user","content":"I am learning backend development"}])
        assert result["response_mode"] == "configured-model"
        assert result["intent"] == "engineering"
        assert result["suggested_actions"] == ["Define acceptance criteria"]
        assert result["memory_matches"]


def test_technology_feed_allowlist_and_response_size_bound(monkeypatch):
    import pytest
    import httpx
    from app.intelligence import FEEDS, MAX_FEED_BYTES, fetch_feed
    expected = {"GitHub Blog", "Python Insider", "Mozilla Hacks", "Microsoft DevBlogs", "Docker Blog", "NVIDIA Developer Blog", "Google Developers Blog"}
    assert {feed["name"] for feed in FEEDS} == expected
    class OversizedResponse:
        url = httpx.URL(FEEDS[0]["url"])
        content = b"x" * (MAX_FEED_BYTES + 1)
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def iter_bytes(self): yield self.content
        def raise_for_status(self): pass
    monkeypatch.setattr("app.intelligence.httpx.stream", lambda *args, **kwargs: OversizedResponse())
    with pytest.raises(ValueError, match="size limit"):
        fetch_feed(FEEDS[0])


def test_model_mission_plan_validates_agents_and_appends_final_reviewer(monkeypatch):
    import pytest
    from app.config import settings
    from app.services import model_mission_plan
    monkeypatch.setattr(settings, "ai_api_key", "key")
    monkeypatch.setattr(settings, "ai_model", "model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr("app.llm.complete_json", lambda *args, **kwargs: {"steps":[{"agent":"engineer","instruction":"Define API contracts and acceptance criteria."},{"agent":"tutor","instruction":"Explain the core concepts and prerequisites."}]})
    plan = model_mission_plan("Build a task API", "Create a validated task API", "guided")
    assert [step["agent"] for step in plan] == ["engineer", "tutor", "reviewer"]
    assert [step["sequence"] for step in plan] == [1, 2, 3]
    monkeypatch.setattr("app.llm.complete_json", lambda *args, **kwargs: {"steps":[{"agent":"shell","instruction":"Run arbitrary shell."}]})
    with pytest.raises(ValueError, match="unknown specialist"):
        model_mission_plan("Unsafe", "Run commands", "guided")


def test_technology_feed_parses_atom_dates_and_canonicalizes_tracking_urls():
    from app.intelligence import _date, _safe_link
    parsed = _date("2026-12-05T10:30:00Z")
    assert parsed == "2026-12-05T10:30:00+00:00"
    assert _safe_link("https://github.blog/updates/?utm_source=feed&ref=home#section",
                      {"github.blog"}) == "https://github.blog/updates"
    assert _safe_link("https://user@github.blog/updates", {"github.blog"}) is None
    assert _safe_link("https://github.blog:8443/updates", {"github.blog"}) is None


def test_technology_feed_deduplicates_and_ranks_by_publication_freshness():
    from datetime import datetime, timezone
    from app.intelligence import rank_and_dedupe
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    items = [
        {"title": "Older update", "url": "https://github.blog/old?utm_source=rss",
         "source": "GitHub Blog", "published_at": "2026-11-01T00:00:00+00:00", "summary": "Old"},
        {"title": "New update", "url": "https://github.blog/new",
         "source": "Python Insider", "published_at": "2026-12-05T00:00:00+00:00", "summary": "Recent"},
        {"title": "Duplicate new update", "url": "https://github.blog/new/?utm_campaign=feed#top",
         "source": "Mozilla Hacks", "published_at": "2026-12-05T00:00:00+00:00", "summary": "A longer recent summary"},
    ]
    ranked = rank_and_dedupe(items, now)
    assert len(ranked) == 2
    assert ranked[0]["url"] == "https://github.blog/new"
    assert ranked[0]["freshness"] == "fresh"
    assert ranked[0]["verification_status"] == "source-not-independently-verified"
    assert "Python Insider" in ranked[0]["also_reported_by"] or "Mozilla Hacks" in ranked[0]["also_reported_by"]
    assert ranked[1]["freshness"] == "older"
