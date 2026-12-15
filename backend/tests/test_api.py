from fastapi.testclient import TestClient
from app.main import app

def test_health_status_agents():
    with TestClient(app) as client:
        assert client.get("/health").status_code==200
        assert client.get("/api/v1/status").json()["phases"]==22
        assert len(client.get("/api/v1/agents").json())>=5

def test_implementation_tracker_reports_all_22_current_phases():
    with TestClient(app) as client:
        response = client.get("/api/v1/implementation")
        assert response.status_code == 200
        rows = response.json()
        assert [row["phase"] for row in rows] == list(range(1, 23))
        by_phase = {row["phase"]: row for row in rows}
        assert by_phase[11]["name"] == "Monetization & Business Intelligence"
        assert "invoice" in by_phase[11]["note"].lower()
        assert by_phase[13]["status"] == "bounded"
        assert "in-app" in by_phase[13]["note"]
        assert by_phase[14]["status"] == "implemented"
        assert "database-backed" in by_phase[14]["note"]
        assert by_phase[22]["name"] == "Adaptive Skill Intelligence & Retention"
        assert by_phase[22]["status"] == "experimental"


def test_resource_crud_and_secret_rejection():
    with TestClient(app) as client:
        made=client.post("/api/v1/resources/goal",json={"title":"Finish DSA module","payload":{"target":"January"}})
        assert made.status_code==200
        row=made.json()
        changed=client.patch(f"/api/v1/resources/goal/{row['id']}",json={"status":"completed"})
        assert changed.json()["status"]=="completed"
        unsafe=client.post("/api/v1/resources/integration",json={"title":"Unsafe","payload":{"nested":{"client_secret":"x"}}})
        assert unsafe.status_code==422

def test_chat_memory_and_mission_flow():
    with TestClient(app) as client:
        client.post("/api/v1/memory",json={"category":"preference","content":"I am learning Python","importance":5,"tags":["python"]})
        chat=client.post("/api/v1/kernel/chat",json={"message":"Help me learn Python"})
        assert chat.status_code==200 and chat.json()["intent"]=="learning"
        mission=client.post("/api/v1/missions",json={"title":"Learn Python","objective":"learn Python fundamentals","mode":"guided"})
        run=client.post(f"/api/v1/missions/{mission.json()['id']}/run")
        assert run.status_code==200 and run.json()["status"]=="completed"
        assert run.json()["result"]["steps"][0]["artifact"]["type"] == "learning_plan"
        assert "does not mean" in run.json()["result"]["completion_meaning"]
        detail = client.get(f"/api/v1/missions/{mission.json()['id']}")
        assert detail.status_code == 200 and len(detail.json()["steps"]) == 3
        assert detail.json()["steps"][0]["output"]["artifact"]["type"] == "learning_plan"
        rerun = client.post(f"/api/v1/missions/{mission.json()['id']}/run")
        assert rerun.status_code == 200 and len(rerun.json()["result"]["steps"]) == 3

def test_academy_capability_api():
    with TestClient(app) as client:
        paths = client.get("/api/v1/academy/paths")
        assert paths.status_code == 200 and len(paths.json()) >= 3
        path = paths.json()[0]
        tree = client.get(f"/api/v1/academy/paths/{path['id']}")
        assert tree.status_code == 200 and tree.json()["progress"]["total"] >= 5
        first = tree.json()["nodes"][0]
        second = tree.json()["nodes"][1]
        locked = client.post(f"/api/v1/academy/skills/{second['id']}/stages/understand/complete", json={"evidence":"This is a sufficiently detailed piece of evidence."})
        assert locked.status_code == 409
        accepted = client.post(f"/api/v1/academy/skills/{first['id']}/stages/understand/complete", json={"evidence":"Explained the concept with an example and rationale."})
        assert accepted.status_code == 200
        journey = client.get("/api/v1/academy/journey.md")
        assert journey.status_code == 200 and "Learning Journey" in journey.text


def test_academy_rejects_invalid_stage_payload_at_api_boundary():
    with TestClient(app) as client:
        paths = client.get("/api/v1/academy/paths").json()
        tree = client.get(f"/api/v1/academy/paths/{paths[0]['id']}").json()
        skill_id = tree["nodes"][0]["id"]
        response = client.post(
            f"/api/v1/academy/skills/{skill_id}/stages/understand/complete",
            json={"evidence": "tiny"},
        )
        assert response.status_code == 422

def test_growth_analytics_and_tutor_feedback_endpoints():
    with TestClient(app) as client:
        growth = client.get("/api/v1/analytics/growth")
        assert growth.status_code == 200
        assert growth.json()["window_days"] == 14
        assert "forecast" not in growth.json()
        assert growth.json()["trend"] in {"improving", "declining", "steady"}
        paths = client.get("/api/v1/academy/paths").json()
        tree = client.get(f"/api/v1/academy/paths/{paths[0]['id']}").json()
        skill = next(node for node in tree["nodes"] if node["unlocked"])
        feedback = client.post("/api/v1/academy/tutor/feedback", json={"skill_id": skill["id"], "stage": "understand", "response": "I think this works because the input is sorted. For example, I tested the output and verified the result, however there are edge cases."})
        assert feedback.status_code == 200
        assert feedback.json()["skill_id"] == skill["id"]
        invalid = client.post("/api/v1/engineering/run-python", json={"files": [{"name": "../main.py", "content": "pass"}]})
        assert invalid.status_code == 422

def test_github_oauth_start_and_state_tamper_rejection(monkeypatch):
    from app.config import settings
    from urllib.parse import urlparse, parse_qs
    monkeypatch.setattr(settings, "github_client_id", "client-id")
    monkeypatch.setattr(settings, "github_client_secret", "client-secret")
    monkeypatch.setattr(settings, "oauth_state_secret", "test-oauth-state-secret")
    with TestClient(app) as client:
        started = client.get("/api/v1/integrations/github/connect")
        assert started.status_code == 200
        auth = urlparse(started.json()["authorization_url"])
        state = parse_qs(auth.query)["state"][0]
        assert "github.com/login/oauth/authorize" in started.json()["authorization_url"]
        rejected = client.get("/api/v1/integrations/github/callback", params={"code":"fake", "state":state+"tampered"})
        assert rejected.status_code == 400

def test_external_payment_is_credential_gated(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "razorpay_key_id", "")
    monkeypatch.setattr(settings, "razorpay_key_secret", "")
    with TestClient(app) as client:
        response = client.post("/api/v1/payments/razorpay/orders", json={"amount_inr": 99, "description": "Test purchase"})
        assert response.status_code == 503


def test_security_headers_and_request_size_limit(monkeypatch):
    from app.config import settings
    from app.main import _rate_limiter
    _rate_limiter.reset()
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        monkeypatch.setattr(settings, "max_request_bytes", 16)
        oversized = client.post("/api/v1/kernel/chat", content=b"{" + b" " * 30 + b"}", headers={"content-type":"application/json"})
        assert oversized.status_code == 413


def test_request_throttling_returns_retry_after(monkeypatch):
    from app.main import _rate_limiter
    _rate_limiter.reset()
    monkeypatch.setattr(_rate_limiter, "limit", 1)
    with TestClient(app) as client:
        first = client.get("/api/v1/status")
        second = client.get("/api/v1/status")
        assert first.status_code == 200
        assert second.status_code == 429
        assert second.headers["retry-after"]
    _rate_limiter.reset()


def test_razorpay_webhook_updates_order_and_is_idempotent(monkeypatch):
    import hashlib, hmac, json, uuid
    from app.config import settings
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "hook-secret")
    suffix = uuid.uuid4().hex[:12]
    order_id = f"order_{suffix}"
    payment_id = f"pay_{suffix}"
    event_id = f"evt_{suffix}"
    with TestClient(app) as client:
        # Seed the local order record as if it had been created by the credential-gated order endpoint.
        from app.db import SessionLocal
        from app.models import Resource
        with SessionLocal() as db:
            db.add(Resource(owner_id="local", resource_type="payment", title="Webhook test", status="pending", payload={"provider":"razorpay","order_id":order_id,"payment_status":"created","amount":9900}))
            db.commit()
        body = json.dumps({"event":"payment.captured","payload":{"payment":{"entity":{"id":payment_id,"order_id":order_id,"status":"captured","amount":9900,"currency":"INR"}}}}).encode()
        signature = hmac.new(b"hook-secret", body, hashlib.sha256).hexdigest()
        headers = {"X-Razorpay-Signature":signature,"X-Razorpay-Event-Id":event_id,"Content-Type":"application/json"}
        first = client.post("/api/v1/payments/razorpay/webhook", content=body, headers=headers)
        second = client.post("/api/v1/payments/razorpay/webhook", content=body, headers=headers)
        assert first.status_code == 200 and first.json()["matched_order"] is True and first.json()["amount_matches"] is True
        assert second.status_code == 200 and second.json()["idempotent"] is True
        with SessionLocal() as db:
            row = next(item for item in db.query(Resource).filter_by(resource_type="payment", title="Webhook test").all() if item.payload.get("order_id") == order_id)
            assert row.status == "completed" and row.payload["payment_status"] == "paid"


def test_payment_verification_rejects_amount_mismatch(monkeypatch):
    from app.db import SessionLocal
    from app.models import Resource
    import app.main as main_module
    with SessionLocal() as db:
        db.add(Resource(owner_id="local", resource_type="payment", title="Amount mismatch test", status="pending", payload={"provider":"razorpay","order_id":"order_amount_check","amount":9900,"payment_status":"created"}))
        db.commit()
    monkeypatch.setattr(main_module, "verify_razorpay_signature", lambda *args: True)
    monkeypatch.setattr(main_module, "fetch_razorpay_payment", lambda *args: {"captured":True,"status":"captured","amount":100,"currency":"INR","order_id":"order_amount_check"})
    with TestClient(app) as client:
        response = client.post("/api/v1/payments/razorpay/verify", json={"order_id":"order_amount_check","payment_id":"pay_amount_check","signature":"x"*64})
        assert response.status_code == 400
        assert "amount or currency" in response.json()["detail"]


def test_academy_tutor_uses_configured_model_provider(monkeypatch):
    from app.config import settings
    import app.main as main_module
    monkeypatch.setattr(settings, "ai_api_key", "configured-key")
    monkeypatch.setattr(settings, "ai_model", "configured-model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr(main_module, "model_tutor_feedback", lambda skill, stage, response: {"skill_id":skill["id"],"stage":stage,"verdict":"developing","feedback":"Add a test case.","strengths":[],"gaps":["test case"],"next_exercise":"Test an empty input.","confidence":"medium","coaching_mode":"configured-model","limitation":"Advisory only."})
    with TestClient(app) as client:
        paths = client.get("/api/v1/academy/paths").json()
        tree = client.get(f"/api/v1/academy/paths/{paths[0]['id']}").json()
        skill = next(node for node in tree["nodes"] if node["unlocked"])
        response = client.post("/api/v1/academy/tutor/feedback", json={"skill_id":skill["id"],"stage":"solve","response":"I tried this approach."})
        assert response.status_code == 200
        assert response.json()["coaching_mode"] == "configured-model"
        assert response.json()["next_exercise"] == "Test an empty input."


def test_chat_route_uses_configured_model_and_persists_mode(monkeypatch):
    from app.config import settings
    from app.db import SessionLocal
    from app.models import Conversation, Message
    import app.main as main_module
    monkeypatch.setattr(settings, "ai_api_key", "configured-key")
    monkeypatch.setattr(settings, "ai_model", "configured-model")
    monkeypatch.setattr(settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr(main_module, "model_chat_reply", lambda db, text, history: {"reply":"Let's define the API contract first.","intent":"engineering","entities":["API"],"suggested_actions":["Write acceptance criteria"],"memory_matches":[],"response_mode":"configured-model"})
    with TestClient(app) as client:
        response = client.post("/api/v1/kernel/chat", json={"message":"Help me design an API"})
        assert response.status_code == 200
        assert response.json()["response_mode"] == "configured-model"
        conversation_id = response.json()["conversation_id"]
    with SessionLocal() as db:
        messages = db.query(Message).filter_by(conversation_id=conversation_id).order_by(Message.id).all()
        assert messages[-1].metadata_json["response_mode"] == "configured-model"


def test_razorpay_webhook_rejects_signed_non_object_json(monkeypatch):
    import hashlib, hmac
    from app.config import settings
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "hook-secret")
    body = b'["not", "an", "event-object"]'
    signature = hmac.new(b"hook-secret", body, hashlib.sha256).hexdigest()
    with TestClient(app) as client:
        response = client.post("/api/v1/payments/razorpay/webhook", content=body, headers={"X-Razorpay-Signature":signature,"X-Razorpay-Event-Id":"evt_invalid_shape_01"})
        assert response.status_code == 400


def test_subscription_creation_and_webhook_lifecycle(monkeypatch):
    import hashlib, hmac, json, uuid
    from app.config import settings
    import app.main as main_module
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "subscription-hook-secret")
    subscription_id = "sub_test_" + uuid.uuid4().hex[:12]
    monkeypatch.setattr(main_module, "create_razorpay_subscription", lambda *args: {"id":subscription_id,"status":"created","short_url":"https://rzp.io/i/example","plan_id":"plan_123456","total_count":12,"key_id":"rzp_test_key"})
    with TestClient(app) as client:
        created = client.post("/api/v1/payments/razorpay/subscriptions", json={"plan_id":"plan_123456","total_count":12,"quantity":1,"customer_notify":True})
        assert created.status_code == 200 and created.json()["id"] == subscription_id
        body = json.dumps({"event":"subscription.activated","payload":{"subscription":{"entity":{"id":subscription_id,"status":"active","current_start":1800000000,"current_end":1802592000,"paid_count":1,"remaining_count":11}}}}).encode()
        signature = hmac.new(b"subscription-hook-secret", body, hashlib.sha256).hexdigest()
        response = client.post("/api/v1/payments/razorpay/webhook", content=body, headers={"X-Razorpay-Signature":signature,"X-Razorpay-Event-Id":"evt_sub_"+uuid.uuid4().hex[:12]})
        assert response.status_code == 200 and response.json()["matched_subscription"] is True
        listed = client.get("/api/v1/payments/razorpay/subscriptions")
        item = next(row for row in listed.json() if row["subscription_id"] == subscription_id)
        assert item["status"] == "active"
        denied = client.post(f"/api/v1/payments/razorpay/subscriptions/{subscription_id}/cancel", json={"confirm_cancel":False})
        assert denied.status_code == 400
        monkeypatch.setattr(main_module, "cancel_razorpay_subscription", lambda sid, at_cycle: {"id":sid,"status":"cancelled","cancel_at_cycle_end":at_cycle})
        cancelled = client.post(f"/api/v1/payments/razorpay/subscriptions/{subscription_id}/cancel", json={"confirm_cancel":True,"cancel_at_cycle_end":False})
        assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
        repeated = client.post(f"/api/v1/payments/razorpay/subscriptions/{subscription_id}/cancel", json={"confirm_cancel":True,"cancel_at_cycle_end":False})
        assert repeated.status_code == 409


def test_refund_requires_confirmation_and_webhook_reconciles_partial_refund(monkeypatch):
    import hashlib, hmac, json, uuid
    from app.config import settings
    from app.db import SessionLocal
    from app.models import Resource
    import app.main as main_module
    suffix = uuid.uuid4().hex[:12]
    order_id = "order_refund_" + suffix
    payment_id = "pay_refund_" + suffix
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "refund-hook-secret")
    refund_provider_calls = []
    def fake_refund_provider(pid, amount, key):
        refund_provider_calls.append((pid, amount, key))
        return {"id":"rfnd_"+suffix,"payment_id":pid,"amount":amount,"status":"pending"}
    monkeypatch.setattr(main_module, "create_razorpay_refund", fake_refund_provider)
    with SessionLocal() as db:
        db.add(Resource(owner_id="local", resource_type="payment", title="Refund test", status="completed", payload={"provider":"razorpay","order_id":order_id,"payment_id":payment_id,"amount":9900,"payment_status":"paid","refunded_amount":0}))
        db.commit()
    with TestClient(app) as client:
        denied = client.post(f"/api/v1/payments/razorpay/{order_id}/refunds", json={"confirm_refund":False,"amount_inr":25,"idempotency_key":"refund-test-"+suffix})
        assert denied.status_code == 400
        refund = client.post(f"/api/v1/payments/razorpay/{order_id}/refunds", json={"confirm_refund":True,"amount_inr":25,"idempotency_key":"refund-test-"+suffix})
        assert refund.status_code == 200 and refund.json()["amount"] == 2500
        repeated = client.post(f"/api/v1/payments/razorpay/{order_id}/refunds", json={"confirm_refund":True,"amount_inr":25,"idempotency_key":"refund-test-"+suffix})
        assert repeated.status_code == 200 and repeated.json()["idempotent"] is True
        assert len(refund_provider_calls) == 1
        body = json.dumps({"event":"refund.processed","payload":{"refund":{"entity":{"id":"rfnd_"+suffix,"payment_id":payment_id,"amount":2500,"status":"processed","notes":{"companion_refund_idempotency_key":"refund-test-"+suffix}}}}}).encode()
        signature = hmac.new(b"refund-hook-secret", body, hashlib.sha256).hexdigest()
        response = client.post("/api/v1/payments/razorpay/webhook", content=body, headers={"X-Razorpay-Signature":signature,"X-Razorpay-Event-Id":"evt_refund_"+suffix})
        assert response.status_code == 200 and response.json()["matched_refund_payment"] is True
        # A delayed duplicate capture event must not revert the refunded balance.
        capture_body = json.dumps({"event":"payment.captured","payload":{"payment":{"entity":{"id":payment_id,"order_id":order_id,"status":"captured","amount":9900,"currency":"INR"}}}}).encode()
        capture_signature = hmac.new(b"refund-hook-secret", capture_body, hashlib.sha256).hexdigest()
        stale_capture = client.post("/api/v1/payments/razorpay/webhook", content=capture_body, headers={"X-Razorpay-Signature":capture_signature,"X-Razorpay-Event-Id":"evt_stale_capture_"+suffix})
        assert stale_capture.status_code == 200
        failed_body = json.dumps({"event":"refund.failed","payload":{"refund":{"entity":{"id":"rfnd_"+suffix,"payment_id":payment_id,"amount":2500,"status":"failed","notes":{"companion_refund_idempotency_key":"refund-test-"+suffix}}}}}).encode()
        failed_signature = hmac.new(b"refund-hook-secret", failed_body, hashlib.sha256).hexdigest()
        stale_failure = client.post("/api/v1/payments/razorpay/webhook", content=failed_body, headers={"X-Razorpay-Signature":failed_signature,"X-Razorpay-Event-Id":"evt_stale_refund_failure_"+suffix})
        assert stale_failure.status_code == 200
    with SessionLocal() as db:
        row = next(item for item in db.query(Resource).filter_by(resource_type="payment").all() if item.payload.get("order_id")==order_id)
        assert row.payload["refunded_amount"] == 2500
        assert row.payload["payment_status"] == "partially_refunded"
        assert row.status == "partially_refunded"


def test_hidden_test_challenge_assessment_uses_isolated_runner(monkeypatch):
    import app.main as main_module
    from app.challenges import PYTHON_CHALLENGES
    challenge_id = "sum-two-numbers"
    tests = PYTHON_CHALLENGES[challenge_id]["tests"]
    calls = []
    def fake_runner(files, entrypoint, stdin, timeout):
        calls.append((entrypoint, timeout))
        expected = next(case["expected"] for case in tests if case["stdin"] == stdin)
        return {"status":"passed","stdout":expected,"stderr":"","timed_out":False,"host_fallback":False}
    monkeypatch.setattr(main_module, "run_python", fake_runner)
    with TestClient(app) as client:
        listing = client.get("/api/v1/engineering/challenges")
        item = next(challenge for challenge in listing.json() if challenge["id"] == challenge_id)
        assert item["test_count"] == len(tests)
        assert "tests" not in item and "expected" not in str(item)
        response = client.post(f"/api/v1/engineering/challenges/{challenge_id}/assess", json={"files":[{"name":"main.py","content":"print(1)"}]})
        assert response.status_code == 200
        assert response.json()["status"] == "passed" and response.json()["score"] == 100
        assert len(calls) == len(tests) and all(timeout == 5 for _, timeout in calls)


def test_hidden_test_challenge_assessment_records_failed_case(monkeypatch):
    import app.main as main_module
    from app.challenges import PYTHON_CHALLENGES
    challenge_id = "count-vowels"
    first = PYTHON_CHALLENGES[challenge_id]["tests"][0]
    monkeypatch.setattr(main_module, "run_python", lambda *args, **kwargs: {"status":"passed","stdout":"0\n","stderr":"","timed_out":False})
    with TestClient(app) as client:
        response = client.post(f"/api/v1/engineering/challenges/{challenge_id}/assess", json={"files":[{"name":"main.py","content":"print(0)"}]})
        assert response.status_code == 200
        assert response.json()["status"] == "needs_revision"
        assert response.json()["score"] < 100
        assert response.json()["results"][0]["label"] == first["label"]


def test_daily_completion_persists_and_feeds_growth_analytics():
    from datetime import datetime, timezone
    with TestClient(app) as client:
        created = client.post("/api/v1/resources/feed_item", json={"title":"Persisted daily task","payload":{"category":"Programming","completed":False}})
        assert created.status_code == 200
        row = created.json()
        completed_at = datetime.now(timezone.utc).isoformat()
        updated = client.patch(f"/api/v1/resources/feed_item/{row['id']}", json={"status":"completed","payload":{"category":"Programming","completed":True,"completed_at":completed_at}})
        assert updated.status_code == 200 and updated.json()["payload"]["completed"] is True
        stored = next(item for item in client.get("/api/v1/resources/feed_item").json() if item["id"] == row["id"])
        assert stored["status"] == "completed"
        growth = client.get("/api/v1/analytics/growth").json()
        assert growth["completed_records"] >= 1
        assert any(day["events"] > 0 for day in growth["activity"])


def test_character_studio_profile_script_timeline_and_capabilities():
    with TestClient(app) as client:
        caps = client.get("/api/v1/character-studio/capabilities")
        assert caps.status_code == 200 and caps.json()["local_first"] is True
        made = client.post("/api/v1/character-studio/characters", json={
            "name": "Mira", "style": "anime", "personality": "friendly_tutor",
            "hair": "midnight blue", "eyes": "violet", "outfit": "lavender outfit"
        })
        assert made.status_code == 200
        character = made.json()
        assert character["identity_fingerprint"] and character["version"] == 1
        portrait = client.get(character["portrait_url"])
        assert portrait.status_code == 200 and "<svg" in portrait.text
        updated = client.patch(f"/api/v1/character-studio/characters/{character['id']}", json={"outfit": "blue jacket"})
        assert updated.status_code == 200 and updated.json()["version"] == 2
        parsed = client.post("/api/v1/character-studio/scripts/parse", json={
            "title": "Lesson", "character_ids": [character["id"]],
            "script": "Scene 1: Classroom\nMira: [emotion=happy] [gesture=wave] Hello there!"
        })
        assert parsed.status_code == 200
        assert parsed.json()["scenes"][0]["dialogue"][0]["emotion"] == "happy"
        project = client.post("/api/v1/character-studio/projects", json={
            "title": "Mira lesson", "character_ids": [character["id"]],
            "script": "Mira: [emotion=happy] [gesture=wave] Welcome to this lesson."
        })
        assert project.status_code == 200
        project_id = project.json()["id"]
        timeline = client.get(f"/api/v1/character-studio/projects/{project_id}/timeline.json")
        assert timeline.status_code == 200 and len(timeline.json()["clips"]) == 1
        clip = timeline.json()["clips"][0]
        clip["end_ms"] = clip["end_ms"] + 500
        edited = client.patch(f"/api/v1/character-studio/projects/{project_id}/timeline", json={"timeline": timeline.json()})
        assert edited.status_code == 200 and edited.json()["timeline"]["version"] == 2
        invalid = client.patch(f"/api/v1/character-studio/projects/{project_id}/timeline", json={"timeline": {"clips": [{"start_ms": 50, "end_ms": 10}]}})
        assert invalid.status_code == 422


def test_character_studio_validation_and_speech_fallback():
    with TestClient(app) as client:
        invalid = client.post("/api/v1/character-studio/characters", json={"name": "Bad", "style": "2d-sprite"})
        assert invalid.status_code == 422
        made = client.post("/api/v1/character-studio/characters", json={"name": "Tutor"})
        character_id = made.json()["id"]
        speech = client.post("/api/v1/character-studio/avatar/speak", json={"character_id": character_id, "text": "Hello learner"})
        assert speech.status_code == 200
        assert speech.json()["duration_ms"] > 0
        assert speech.json()["visemes"]
        missing = client.get("/api/v1/character-studio/characters/999999")
        assert missing.status_code == 404


def test_character_and_timeline_version_history_and_multi_speaker_mapping():
    with TestClient(app) as client:
        first = client.post("/api/v1/character-studio/characters", json={"name": "Mira", "outfit": "purple dress"}).json()
        second = client.post("/api/v1/character-studio/characters", json={"name": "Arjun", "presentation": "masculine", "outfit": "blue jacket"}).json()
        changed = client.patch(f"/api/v1/character-studio/characters/{first['id']}", json={"outfit": "white coat"})
        assert changed.status_code == 200 and changed.json()["version"] == 2
        versions = client.get(f"/api/v1/character-studio/characters/{first['id']}/versions")
        assert versions.status_code == 200 and len(versions.json()) == 1
        restored = client.post(f"/api/v1/character-studio/characters/{first['id']}/versions/restore/0")
        assert restored.status_code == 200 and restored.json()["outfit"] == "purple dress"
        project = client.post("/api/v1/character-studio/projects", json={
            "title": "Two tutors", "character_ids": [first["id"], second["id"]],
            "script": "Mira: Hello there.\nArjun: Welcome to the session."
        }).json()
        clips = project["timeline"]["clips"]
        assert clips[0]["character_id"] == first["id"]
        assert clips[1]["character_id"] == second["id"]
        clip = dict(clips[0]); clip["end_ms"] += 100
        changed_timeline = client.patch(f"/api/v1/character-studio/projects/{project['id']}/timeline", json={"timeline": {"clips": [clip, clips[1]], "version": 1}})
        assert changed_timeline.status_code == 200
        history = client.get(f"/api/v1/character-studio/projects/{project['id']}/timeline/versions")
        assert history.status_code == 200 and len(history.json()) == 1
        restored_timeline = client.post(f"/api/v1/character-studio/projects/{project['id']}/timeline/restore/0")
        assert restored_timeline.status_code == 200
        assert restored_timeline.json()["timeline"]["clips"][0]["end_ms"] == clips[0]["end_ms"]


def test_character_studio_generation_fallback_and_script_bounds(monkeypatch):
    monkeypatch.setenv("COMPANION_DIFFUSION_MODEL", "")
    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={"name": "Local Mira"}).json()
        generated = client.post(f"/api/v1/character-studio/characters/{character['id']}/generate", json={"prompt": "portrait"})
        assert generated.status_code == 200 and generated.json()["mode"] == "procedural-svg"
        oversized = "\n".join(f"Speaker: line {index}" for index in range(251))
        rejected = client.post("/api/v1/character-studio/scripts/parse", json={"title": "Too large", "script": oversized})
        assert rejected.status_code == 422
        project = client.post("/api/v1/character-studio/projects", json={
            "title": "Identity validation", "character_ids": [character["id"]],
            "script": "Mira: A small test scene."
        }).json()
        clip = dict(project["timeline"]["clips"][0]); clip["character_id"] = 999999
        invalid = client.patch(f"/api/v1/character-studio/projects/{project['id']}/timeline", json={"timeline": {"clips": [clip]}})
        assert invalid.status_code == 422


def test_engineering_arena_catalog_mentor_and_anti_farming(monkeypatch):
    import app.engineering_arena as arena
    from app.db import SessionLocal
    from app.models import Resource
    from sqlalchemy import delete
    with SessionLocal() as db:
        db.execute(delete(Resource).where(Resource.resource_type.in_(["engineering_attempt", "engineering_reward", "engineering_achievement", "pattern_attempt", "pattern_reward", "engineering_interview"])))
        db.commit()
    with TestClient(app) as client:
        tracks = client.get("/api/v1/engineering-arena/tracks")
        assert tracks.status_code == 200 and len(tracks.json()) == 10
        all_problems=client.get("/api/v1/engineering-arena/problems")
        assert all_problems.status_code==200 and len(all_problems.json())>=60
        from collections import Counter
        distribution=Counter(problem["track_id"] for problem in all_problems.json())
        assert distribution["dsa"]>=30 and all(distribution[track["id"]]>=3 for track in tracks.json() if track["id"]!="dsa")
        listing = client.get("/api/v1/engineering-arena/problems", params={"track_id":"dsa"})
        assert listing.status_code == 200 and len(listing.json()) >= 5
        detail = client.get("/api/v1/engineering-arena/problems/two-sum")
        assert detail.status_code == 200
        assert len(detail.json()["visible_tests"]) == 1
        assert "hidden" not in str(detail.json()["visible_tests"])
        assert client.get("/api/v1/engineering-arena/problems/two-sum/editorial").status_code==403
        mentor = client.post("/api/v1/engineering-arena/mentor", json={"problem_id":"two-sum","mode":"hint","language":"en","hint_level":2})
        assert mentor.status_code == 200 and "hash map" in mentor.json()["content"].lower()
        flow = client.get("/api/v1/engineering-arena/visualization/two-sum")
        assert flow.status_code == 200 and "flowchart TD" in flow.json()["flowchart"]
        expected = {"2 7 11 15":"0 1", "-3 4 3 90":"0 2", "1 5 8 12 20":"3 4"}
        def fake_execute(language, code, stdin, timeout=5):
            lines = stdin.splitlines()
            array = lines[1]
            return {"status":"passed","stdout":expected[array]+"\n","stderr":"","execution_ms":1}
        monkeypatch.setattr(arena, "_execute", fake_execute)
        payload = {"problem_id":"two-sum","language":"python","code":"print('solution')","explanation":"I used a complement lookup.","approach":"Hash map"}
        first = client.post("/api/v1/engineering-arena/submit", json=payload)
        second = client.post("/api/v1/engineering-arena/submit", json=payload)
        assert first.status_code == 200 and first.json()["status"] == "accepted" and first.json()["xp_awarded"] == 50
        assert second.status_code == 200 and second.json()["xp_awarded"] == 0
        editorial=client.get("/api/v1/engineering-arena/problems/two-sum/editorial")
        assert editorial.status_code==200 and editorial.json()["pseudocode"] and editorial.json()["flowchart"]
        profile = client.get("/api/v1/engineering-arena/profile")
        assert profile.json()["problems_solved"] == 1 and profile.json()["xp"] == 50
        history = client.get("/api/v1/engineering-arena/attempts", params={"problem_id":"two-sum"})
        assert history.status_code == 200 and len(history.json()) >= 2


def test_mission_control_project_forge_and_proof_of_skill_workflows():
    with TestClient(app) as client:
        templates = client.get("/api/v4/academy/mission-templates")
        assert templates.status_code == 200 and len(templates.json()) >= 3
        mission = client.post("/api/v4/academy/missions", json={
            "title":"Build a URL shortener API", "problem_statement":"Build a service that creates short links and safely redirects requests.",
            "deliverables":["API","Database","Tests"], "required_skills":["Python","FastAPI"],
            "tasks":["Design schema","Implement endpoints","Write tests"]
        })
        assert mission.status_code == 200 and mission.json()["status"] == "planned"
        mission_id = mission.json()["id"]
        invalid_submit = client.patch(f"/api/v4/academy/missions/{mission_id}", json={"status":"submitted","repository_url":"https://github.com/example/demo"})
        assert invalid_submit.status_code == 409
        started = client.patch(f"/api/v4/academy/missions/{mission_id}", json={"status":"in_progress","completed_tasks":[0,1,2]})
        assert started.status_code == 200 and started.json()["status"] == "in_progress"
        submitted = client.patch(f"/api/v4/academy/missions/{mission_id}", json={"status":"submitted","repository_url":"https://github.com/example/demo"})
        assert submitted.status_code == 200
        completed = client.patch(f"/api/v4/academy/missions/{mission_id}", json={"status":"completed","review_score":90,"review_notes":"All deliverables and tests were reviewed."})
        assert completed.status_code == 200 and completed.json()["status"] == "completed"
        plan = client.post("/api/v4/academy/projects/plan", json={"intent":"Build a RAG knowledge assistant with React frontend, Python backend and Docker."})
        assert plan.status_code == 200 and "RAG" in plan.json()["tech_stack"]
        project_id = plan.json()["id"]
        started_project = client.patch(f"/api/v4/academy/projects/{project_id}", json={"status":"building"})
        assert started_project.status_code == 200
        testing = client.patch(f"/api/v4/academy/projects/{project_id}", json={"status":"testing","completed_milestones":[0,1,2,3]})
        assert testing.status_code == 200
        deployed = client.patch(f"/api/v4/academy/projects/{project_id}", json={"status":"deployed","deployment_url":"https://example.com"})
        assert deployed.status_code == 200 and deployed.json()["status"] == "deployed"
        evidence = client.get("/api/v4/academy/evidence")
        assert evidence.status_code == 200
        assert any(item["evidence_type"]=="engineering_mission" and item["status"]=="reviewed" for item in evidence.json())
        assert any(item["evidence_type"]=="deployed_project" and item["status"]=="self_reported" for item in evidence.json())
        saved_profile = client.post("/api/v4/academy/career/profile", json={"target_role":"AI Engineer","self_reported_skills":["Python","RAG"],"summary":"Building applied AI systems."})
        assert saved_profile.status_code == 200
        comparison = client.post("/api/v4/academy/career/compare", json={"role_title":"AI Engineer","required_skills":["Python","RAG","Kubernetes"]})
        assert comparison.status_code == 200 and comparison.json()["total"] == 3
        portfolio = client.get("/api/v4/academy/portfolio")
        assert portfolio.status_code == 200 and portfolio.json()["evidence_count"] >= 2
        resume = client.get("/api/v4/academy/career/resume-evidence.md")
        assert resume.status_code == 200 and "Career Evidence Summary" in resume.text
        team = client.post("/api/v4/academy/teams", json={"title":"Capstone team simulation","objective":"Simulate a small team building a full-stack project.","roles":["frontend_engineer","backend_engineer"],"tasks":["Build UI","Build API"]})
        assert team.status_code == 200 and team.json()["mode"] == "single-user-collaboration-simulation"


def test_engineering_arena_database_sql_challenge():
    with TestClient(app) as client:
        problem = client.get("/api/v1/engineering-arena/problems/database-active-orders")
        assert problem.status_code == 200 and "sql" in problem.json()["starter_code"]
        code = problem.json()["starter_code"]["sql"]
        stdin = problem.json()["visible_tests"][0]["stdin"]
        result = client.post("/api/v1/engineering-arena/run", json={"problem_id":"database-active-orders","language":"sql","code":code,"stdin":stdin})
        assert result.status_code == 200 and result.json()["status"] == "passed"
        unsafe = client.post("/api/v1/engineering-arena/run", json={"problem_id":"database-active-orders","language":"sql","code":"DROP TABLE customers;","stdin":stdin})
        assert unsafe.status_code == 200 and unsafe.json()["status"] == "failed"


def test_engineering_arena_topic_hierarchy_pattern_discovery_and_visualization():
    from app.db import SessionLocal
    from app.models import Resource
    from sqlalchemy import delete
    with SessionLocal() as db:
        db.execute(delete(Resource).where(Resource.resource_type.in_(["pattern_attempt","pattern_reward"])))
        db.commit()
    with TestClient(app) as client:
        topics = client.get("/api/v1/engineering-arena/topics")
        ids = {topic["id"] for topic in topics.json()}
        assert {"arrays","strings","linked-lists","stacks","queues","searching","sorting","recursion","trees","graphs","hashing","dynamic-programming","greedy","advanced-patterns"}.issubset(ids)
        visual = client.get("/api/v1/engineering-arena/visualization/reverse-linked-list")
        assert visual.status_code == 200 and len(visual.json()["steps"]) >= 3
        weak = client.post("/api/v1/engineering-arena/pattern-discovery", json={"problem_id":"two-sum","selected_pattern":"Hashing","reasoning":"I picked this because it seems good enough."})
        assert weak.status_code == 200 and weak.json()["reasoning_accepted"] is False and weak.json()["xp_awarded"] == 0
        payload = {"problem_id":"two-sum","selected_pattern":"Hashing","reasoning":"A map gives fast complement lookup and stores previously visited indices."}
        first = client.post("/api/v1/engineering-arena/pattern-discovery", json=payload)
        second = client.post("/api/v1/engineering-arena/pattern-discovery", json=payload)
        assert first.status_code == 200 and first.json()["correct"] is True and first.json()["xp_awarded"] == 20
        assert second.status_code == 200 and second.json()["xp_awarded"] == 0
        editorial=client.get("/api/v1/engineering-arena/problems/two-sum/editorial")
        assert editorial.status_code==200 and editorial.json()["pseudocode"] and editorial.json()["flowchart"]
        profile = client.get("/api/v1/engineering-arena/profile")
        assert profile.json()["xp"] >= 20 and profile.json()["patterns_recognized"] >= 1


def test_system_design_submission_structural_review_gate():
    with TestClient(app) as client:
        design = {
            "components":["WebSocket Gateway","Message Service","Queue","Database"],
            "data_stores":["PostgreSQL","Redis"],
            "delivery_flow":["Authenticate","Persist","Publish","Deliver"],
            "failure_modes":["Queue outage","Database failover"],
            "scaling_strategy":"Scale stateless gateways horizontally and partition conversation streams.",
            "tradeoffs":"Persist before acknowledging a message to favor durability over minimum latency."
        }
        complete = client.post("/api/v1/engineering-arena/submit", json={"problem_id":"system-design-chat","language":"python","code":__import__("json").dumps(design)})
        assert complete.status_code == 200 and complete.json()["score"] == 100
        assert complete.json()["status"] == "review_required"
        assert "expert" in complete.json()["review_note"].lower()
        incomplete = client.post("/api/v1/engineering-arena/submit", json={"problem_id":"system-design-chat","language":"python","code":"{}"})
        assert incomplete.status_code == 200 and incomplete.json()["status"] == "incomplete_design"


def test_blender_glb_export_route_writes_profile_and_asset(monkeypatch, tmp_path):
    import app.character_studio.routes as routes
    from pathlib import Path
    from types import SimpleNamespace
    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={"name":"Exportable Avatar","hair":"long pink hair","eyes":"green"}).json()
        monkeypatch.setattr(routes.shutil, "which", lambda _: "/usr/bin/blender")
        captured = {}
        def fake_run(command, **kwargs):
            captured["command"] = command
            output = Path(command[command.index("--output") + 1])
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(b"glTF-binary-test")
            return SimpleNamespace(stdout="ok", stderr="")
        monkeypatch.setattr(routes.subprocess, "run", fake_run)
        exported = client.post(f"/api/v1/character-studio/characters/{character['id']}/export/glb")
        assert exported.status_code == 200 and exported.json()["status"] == "exported"
        assert "--profile" in captured["command"] and "--output" in captured["command"]
        asset = client.get(f"/api/v1/character-studio/characters/{character['id']}/character.glb")
        assert asset.status_code == 200 and asset.content == b"glTF-binary-test"


def test_character_studio_voice_profile_and_render_constraints():
    with TestClient(app) as client:
        created = client.post("/api/v1/character-studio/characters", json={"name":"Hindi Mentor","language":"hi-IN","voice":{"engine":"piper","voice_id":"hi_IN-test","speed":0.9,"pitch":1.1}})
        assert created.status_code == 200
        character = created.json()
        assert character["language"] == "hi-IN" and character["voice"]["engine"] == "piper"
        project = client.post("/api/v1/character-studio/projects", json={"title":"Render constraints","script":"Mentor: नमस्ते।","character_ids":[character["id"]]})
        assert project.status_code == 200
        odd = client.post(f"/api/v1/character-studio/projects/{project.json()['id']}/render", json={"width":1279,"height":720,"fps":25})
        assert odd.status_code == 422
        fps = client.post(f"/api/v1/character-studio/projects/{project.json()['id']}/render", json={"width":1280,"height":720,"fps":29})
        assert fps.status_code == 422


def test_character_studio_rigged_3d_multi_speaker_render_pipeline(monkeypatch):
    import json
    import uuid
    from pathlib import Path
    from types import SimpleNamespace
    import app.character_studio.service as service
    from app.db import SessionLocal
    with TestClient(app) as client:
        first = client.post("/api/v1/character-studio/characters", json={"name":"Mira","hair":"long blue","eyes":"violet"}).json()
        second = client.post("/api/v1/character-studio/characters", json={"name":"Nova","hair":"short pink","eyes":"green"}).json()
        project = client.post("/api/v1/character-studio/projects", json={"title":"3D multi-speaker lesson","script":"Mira: [emotion=happy] Hello from Mira.\nNova: [emotion=thinking] Hello from Nova.","character_ids":[first["id"],second["id"]]}).json()
        commands=[]
        monkeypatch.setattr(service.shutil,"which",lambda _:"/usr/bin/fake-runtime")
        def fake_speech(text, character, language=None):
            audio_id=uuid.uuid4().hex
            (service.AUDIO_DIR/f"{audio_id}.wav").write_bytes(b"test-wave")
            return {"audio_id":audio_id,"duration_ms":400,"visemes":[{"at_ms":0,"duration_ms":400,"viseme":"aa"}],"engine":"test"}
        monkeypatch.setattr(service,"synthesize_speech",fake_speech)
        def fake_run(command, **kwargs):
            commands.append(command)
            if any("create_companion.py" in str(part) for part in command):
                output=Path(command[command.index("--output")+1])
                output.parent.mkdir(parents=True,exist_ok=True)
                output.write_bytes(b"glb")
                output.with_suffix(".blend").write_bytes(b"blend")
            elif any("render_character_timeline.py" in str(part) for part in command):
                clips=json.loads(Path(command[command.index("--clips")+1]).read_text())
                output=Path(command[command.index("--output-dir")+1])
                fps=int(command[command.index("--fps")+1])
                for clip in clips:
                    folder=output/f"clip_{clip['index']:04d}";folder.mkdir(parents=True,exist_ok=True)
                    count=max(1,__import__("math").ceil(clip["duration_ms"]*fps/1000))
                    for i in range(count):(folder/f"frame_{i:06d}.png").write_bytes(b"png")
            else:
                Path(command[-1]).parent.mkdir(parents=True,exist_ok=True)
                Path(command[-1]).write_bytes(b"rendered")
            return SimpleNamespace(stdout="ok",stderr="")
        monkeypatch.setattr(service.subprocess,"run",fake_run)
        with SessionLocal() as db:
            result=service.render_project(db,project["id"],1280,720,25,"3d")
            assert result["render_mode"]=="blender_3d" and result["character_count"]==2
            assert result["frame_count"]==20
            saved=service.get_project(db,project["id"])
            assert saved.payload["render"]["render_mode"]=="blender_3d"
        assert sum(1 for command in commands if any("create_companion.py" in str(part) for part in command))==2
        assert sum(1 for command in commands if any("render_character_timeline.py" in str(part) for part in command))==2


def test_complete_dsa_topic_universe_and_extended_problem_bank():
    with TestClient(app) as client:
        topics = client.get("/api/v1/engineering-arena/topics").json()
        topic_map = {topic["id"]:topic for topic in topics}
        assert len(topics) >= 20
        expected = {"arrays","strings","linked-lists","stacks","queues","searching","sorting","recursion","trees","graphs","hashing","dynamic-programming","greedy","advanced-patterns","heaps","patterns","graph-algorithms","expression-processing","advanced-dp","compression"}
        assert expected.issubset(topic_map)
        for topic_id in expected:
            assert set(topic_map[topic_id]["progression"]) == {"foundation","intermediate","advanced","boss"}
        problems = client.get("/api/v1/engineering-arena/problems", params={"track_id":"dsa"}).json()
        problem_ids = {problem["id"] for problem in problems}
        assert len(problem_ids) >= 30
        required = {"string-anagram","merge-sort","recursion-grid-paths","greedy-intervals","linked-list-cycle","bst-validation","dsu-components","bit-count","lcs-length","ship-capacity","trie-prefix-count","heap-priority","graph-dfs","kruskal-mst","quick-sort","infix-postfix","coin-change-min","huffman-cost"}
        assert required.issubset(problem_ids)
        for problem_id in required:
            detail = client.get(f"/api/v1/engineering-arena/problems/{problem_id}").json()
            assert set(detail["starter_code"]) == {"c","python"}
            assert detail["test_count"] >= 2
            assert all(not test.get("hidden") for test in detail["visible_tests"])
            assert "tests" not in detail


def test_engineering_mentor_emits_speech_synchronized_visual_cues():
    from app.main import _rate_limiter
    _rate_limiter.reset()
    with TestClient(app) as client:
        response = client.post("/api/v1/engineering-arena/mentor", json={"problem_id":"two-sum","mode":"logic","language":"hi-IN","code":"def solve(nums, target):\\n    pass"})
        assert response.status_code == 200
        data = response.json()
        assert data["language"] == "Hindi"
        assert data["speech_text"]
        assert data["speech_cues"]
        assert all("char_index" in cue and "at_ms" in cue and "step_index" in cue for cue in data["speech_cues"])


def test_dsa_topic_achievements_unlock_from_distinct_accepted_problems(monkeypatch):
    import app.engineering_arena as arena
    from app.db import SessionLocal
    with TestClient(app):
        expected={test["stdin"]:test["expected"] for pid in ("two-sum","max-subarray","sliding-window-max") for test in arena.PROBLEMS[pid]["tests"]}
        monkeypatch.setattr(arena,"_execute",lambda language,code,stdin,timeout: {"status":"passed","stdout":expected[stdin],"stderr":"","execution_ms":1,"memory_limit_mb":128})
        with SessionLocal() as db:
            db.info["principal_id"] = "local"
            for problem_id in ("two-sum","max-subarray","sliding-window-max"):
                result=arena.submit_solution(db,problem_id,"python","def solve():\n    return None","The algorithm handles the required cases.","Use the intended linear-time pattern and preserve the invariant.")
                assert result["status"]=="accepted"
            profile=arena.profile(db)
            assert any(item["id"]=="array-initiate" for item in profile["achievements"])
            assert profile["topic_mastery"]["arrays"]["solved"]>=3


def test_academy_assessment_verification_api():
    from app.db import SessionLocal
    from app.main import _rate_limiter
    _rate_limiter.reset()
    with TestClient(app) as client:
        paths=client.get("/api/v1/academy/paths").json()
        dsa=next(path for path in paths if path["title"]=="Data Structures & Algorithms")
        dsa_tree=client.get(f"/api/v1/academy/paths/{dsa['id']}").json()
        skill=client.get(f"/api/v1/academy/skills/{dsa_tree['nodes'][0]['id']}").json()
        assert skill["assessment_problem_id"]=="two-sum"
        with SessionLocal() as db:
            from app.models import Resource
            db.add(Resource(owner_id="local", resource_type="engineering_attempt",title="API verified Two Sum",status="accepted",payload={"problem_id":"two-sum","result":{"score":90,"functional_score":100}}));db.commit()
        for stage in ["understand","visualize","explore","investigate","solve"]:
            response=client.post(f"/api/v1/academy/skills/{skill['id']}/stages/{stage}/complete",json={"evidence":f"I completed the {stage} stage with documented reasoning."})
            assert response.status_code==200
        verified=client.post(f"/api/v1/academy/skills/{skill['id']}/assess",json={"problem_id":"two-sum"})
        assert verified.status_code==200 and verified.json()["assessment"]["verified"] is True
        wrong=client.post(f"/api/v1/academy/skills/{skill['id']}/assess",json={"problem_id":"max-subarray"})
        assert wrong.status_code==400


def test_daily_challenge_streak_and_interview_session_lifecycle(monkeypatch):
    import app.engineering_arena as arena
    from app.db import SessionLocal
    with TestClient(app):
        with SessionLocal() as db:
            db.info["principal_id"] = "local"
            daily=arena.daily_challenge(db)
            assert daily["problem"]["track_id"]=="dsa"
            marked=arena.mark_daily_challenge(db,daily["problem"]["id"],{"status":"accepted","attempt_id":9001,"score":92})
            assert marked["completed"] is True and marked["streak"]>=1
            again=arena.daily_challenge(db)
            assert again["completed"] is True
            session=arena.start_interview(db,"dsa","mixed",15)
            assert session["status"]=="active" and len(session["questions"])==3
            expected={test["stdin"]:test["expected"] for q in session["questions"] for test in arena.PROBLEMS[q["problem_id"]]["tests"]}
            monkeypatch.setattr(arena,"_execute",lambda language,code,stdin,timeout: {"status":"passed","stdout":expected[stdin],"stderr":"","execution_ms":1,"memory_limit_mb":128})
            for question in session["questions"]:
                response=arena.submit_interview_answer(db,session["id"],question["problem_id"],"python","def solve():\n    return None","Use the optimal data structure and preserve the invariant.","The algorithm is correct for all hidden edge cases.")
                session=response["session"]
            assert session["status"]=="completed" and session["score"]==100
            assert len(arena.interview_history(db))>=1


def test_daily_challenge_and_interview_api_contracts():
    from app.main import _rate_limiter
    _rate_limiter.reset()
    with TestClient(app) as client:
        daily=client.get("/api/v1/engineering-arena/daily-challenge")
        assert daily.status_code==200 and daily.json()["problem"]["track_id"]=="dsa"
        started=client.post("/api/v1/engineering-arena/interviews",json={"track_id":"dsa","difficulty":"mixed","duration_minutes":15})
        assert started.status_code==200
        session=started.json()
        assert session["status"]=="active" and len(session["questions"])==3
        fetched=client.get(f"/api/v1/engineering-arena/interviews/{session['id']}")
        assert fetched.status_code==200 and fetched.json()["id"]==session["id"]
        mentor=client.post("/api/v1/engineering-arena/mentor",json={"problem_id":session["questions"][0]["problem_id"],"mode":"logic","language":"en-IN"})
        assert mentor.status_code==409
        pattern=client.post("/api/v1/engineering-arena/pattern-discovery",json={"problem_id":session["questions"][0]["problem_id"],"selected_pattern":"Hashing","reasoning":"A map gives fast complement lookup and stores visited values."})
        assert pattern.status_code==409
        history=client.get("/api/v1/engineering-arena/interviews")
        assert history.status_code==200 and any(row["id"]==session["id"] for row in history.json())
        from app.db import SessionLocal
        from app.models import Resource
        with SessionLocal() as db:
            active=db.get(Resource,session["id"]);active.status="test-closed";db.commit()


def test_character_studio_render_mode_is_forwarded_to_renderer(monkeypatch):
    import app.character_studio.routes as routes
    from app.character_studio import service

    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={"name": "Render Mode Tutor"}).json()
        project = client.post("/api/v1/character-studio/projects", json={
            "title": "Portrait render mode", "script": "Tutor: Hello.", "character_ids": [character["id"]]
        }).json()
        seen = {}

        def fake_render(db, project_id, width, height, fps, render_mode):
            seen.update(project_id=project_id, width=width, height=height, fps=fps, render_mode=render_mode)
            return {"status": "rendered", "render_mode": render_mode}

        monkeypatch.setattr(service, "render_project", fake_render)
        response = client.post(f"/api/v1/character-studio/projects/{project['id']}/render", json={
            "width": 1280, "height": 720, "fps": 30, "render_mode": "portrait"
        })
        assert response.status_code == 200
        assert response.json()["render_mode"] == "portrait"
        assert seen["render_mode"] == "portrait"


def test_agent_tool_registry_permissions_writes_and_audit():
    with TestClient(app) as client:
        tools = client.get("/api/v1/agents/tools")
        assert tools.status_code == 200
        assert {item["name"] for item in tools.json()} >= {
            "resource.search", "memory.search", "workspace.task.create",
            "academy.course.create", "creator.draft.create"
        }
        workspace = client.post("/api/v1/productivity/workspaces", json={
            "title": "Agent Runtime Workspace", "template": "engineering"
        }).json()
        created = client.post("/api/v1/agents/engineer/tools/workspace.task.create", json={
            "confirm": True,
            "arguments": {"workspace_id": workspace["id"], "title": "Add API tests", "description": "Cover the new endpoint and error cases."}
        })
        assert created.status_code == 200
        assert created.json()["result"]["type"] == "task"
        denied = client.post("/api/v1/agents/tutor/tools/workspace.task.create", json={
            "arguments": {"workspace_id": workspace["id"], "title": "Forbidden task"}
        })
        assert denied.status_code == 403
        invalid_workspace = client.post("/api/v1/agents/engineer/tools/workspace.task.create", json={
            "confirm": True,
            "arguments": {"workspace_id": 999999, "title": "Invalid target"}
        })
        assert invalid_workspace.status_code == 422
        draft = client.post("/api/v1/agents/creator/tools/creator.draft.create", json={
            "confirm": True,
            "arguments": {"title": "Study notes post", "platform": "LinkedIn", "body": "A concise explanation of a useful programming concept with a practical example."}
        })
        assert draft.status_code == 200
        assert draft.json()["result"]["status"] == "draft"


def test_character_studio_persistent_render_job_success_and_retry(monkeypatch):
    from types import SimpleNamespace
    import app.character_studio.service as service
    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={"name": "Render Queue Tutor"}).json()
        project = client.post("/api/v1/character-studio/projects", json={
            "title": "Queued render", "script": "Tutor: A small test render.", "character_ids": [character["id"]]
        }).json()
        calls = {"count": 0}
        def flaky_render(db, project_id, width, height, fps, render_mode):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("Simulated renderer failure")
            return {"status": "rendered", "project_id": project_id, "render_mode": render_mode}
        monkeypatch.setattr(service, "render_project", flaky_render)
        queued = client.post(f"/api/v1/character-studio/projects/{project['id']}/render/jobs", json={
            "width": 1280, "height": 720, "fps": 30, "render_mode": "portrait"
        })
        assert queued.status_code == 200
        job_id = queued.json()["job_id"]
        failed = client.get(f"/api/v1/character-studio/render/jobs/{job_id}")
        assert failed.status_code == 200 and failed.json()["status"] == "failed"
        retried = client.post(f"/api/v1/character-studio/render/jobs/{job_id}/retry")
        assert retried.status_code == 200
        completed = client.get(f"/api/v1/character-studio/render/jobs/{job_id}")
        assert completed.json()["status"] == "completed"
        assert completed.json()["result"]["render_mode"] == "portrait"
        listed = client.get(f"/api/v1/character-studio/projects/{project['id']}/render/jobs")
        assert any(item["job_id"] == job_id for item in listed.json())


def test_character_studio_expression_and_pose_sheet_generation():
    with TestClient(app) as client:
        character = client.post("/api/v1/character-studio/characters", json={"name": "Sheet Character", "hair": "long purple"}).json()
        for kind, expected in (("expressions", 7), ("poses", 6)):
            generated = client.post(f"/api/v1/character-studio/characters/{character['id']}/sheets/{kind}")
            assert generated.status_code == 200
            assert len(generated.json()["variants"]) == expected
            asset = client.get(f"/api/v1/character-studio/characters/{character['id']}/sheets/{kind}.svg")
            assert asset.status_code == 200 and "<svg" in asset.text


def test_character_profile_palette_and_reference_image_validation():
    from io import BytesIO
    from PIL import Image
    with TestClient(app) as client:
        invalid = client.post("/api/v1/character-studio/characters", json={"name": "Bad Palette", "palette": ["red"]})
        assert invalid.status_code == 422
        character = client.post("/api/v1/character-studio/characters", json={"name": "Reference Tutor"}).json()
        image = Image.new("RGB", (8, 8), (120, 80, 180))
        stream = BytesIO(); image.save(stream, format="PNG")
        uploaded = client.post(f"/api/v1/character-studio/characters/{character['id']}/references", files={"file": ("ref.png", stream.getvalue(), "image/png")})
        assert uploaded.status_code == 200
        malformed = client.post(f"/api/v1/character-studio/characters/{character['id']}/references", files={"file": ("bad.png", b"\x89PNG\r\n\x1a\nnot-a-real-png", "image/png")})
        assert malformed.status_code == 415
        refreshed = client.get(f"/api/v1/character-studio/characters/{character['id']}").json()
        assert uploaded.json()["asset"] in refreshed["reference_assets"]


def test_engineering_incident_mode_evidence_and_resolution_gates():
    with TestClient(app) as client:
        catalog = client.get("/api/v1/engineering-arena/incidents")
        assert catalog.status_code == 200 and len(catalog.json()) >= 6
        incident = client.get("/api/v1/engineering-arena/incidents/api-latency-001").json()
        session = client.post("/api/v1/engineering-arena/incidents/api-latency-001/sessions", json={}).json()
        base = {"hypothesis":"The release introduced N+1 profile lookups, increasing connection occupancy and request latency.",
                "root_cause":"The handler calls the profile service once for each order item, exhausting the database connection pool while requests wait.",
                "mitigation":"Roll back the enrichment change or disable the per-item lookup behind a feature flag, then monitor pool wait and p95 latency.",
                "validation":"Compare p95 latency, connection wait, queue depth and request fan-out over a 15 minute window, then run regression tests.",
                "postmortem":"Impact: order requests were slow. Timeline: latency rose after release. Root cause: unbounded per-item fan-out. Corrective action: batch profile reads, add pool saturation alerts and a load test."}
        invalid_ref = client.patch(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}", json={"evidence_refs":["not-real"]})
        assert invalid_ref.status_code == 422
        blocked = client.patch(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}", json={**base,"status":"mitigated"})
        assert blocked.status_code == 409
        refs = [item["id"] for item in incident["evidence"][:2]]
        mitigated = client.patch(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}", json={**base,"evidence_refs":refs,"status":"mitigated"})
        assert mitigated.status_code == 200 and mitigated.json()["status"] == "mitigated"
        resolved = client.patch(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}", json={**base,"evidence_refs":refs,"status":"resolved"})
        assert resolved.status_code == 200 and resolved.json()["status"] == "resolved"
        assert resolved.json()["score"]["evidence_completeness"] >= 80
        mentor = client.post(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}/mentor", json={"mode":"validation"})
        assert mentor.status_code == 200 and mentor.json()["guidance"]


def test_expanded_industry_problem_bank_scoring_and_architecture_editorial():
    import app.engineering_arena as arena
    from app.db import SessionLocal
    from collections import Counter
    counts=Counter(problem["track_id"] for problem in arena.PROBLEMS.values())
    assert len(arena.PROBLEMS)>=60 and len(counts)==10
    assert counts["dsa"]>=30 and all(counts[track]>=3 for track in counts if track!="dsa")
    dsa_review=arena._static_review("two-sum","def solve(nums,target):\n    return []\n","python","Hash map complement lookup","Use a map to find the complement in one pass.",[{"passed":True,"hidden":True}],False)
    general_review=arena._static_review("api-pagination","def paginate(items,cursor,limit):\n    return items[cursor:cursor+limit]\n","python","Cursor pagination preserves stable ordering.","A continuation cursor prevents deep offset scans.",[{"passed":True,"hidden":True}],False)
    assert sum(d["max"] for d in dsa_review["dimensions"])==100
    assert sum(d["max"] for d in general_review["dimensions"])==100
    query=arena.PROBLEMS["database-customer-ltv"]["starter_code"]["sql"]
    for case in arena.PROBLEMS["database-customer-ltv"]["tests"]:
        result=arena._execute("sql",query,case["stdin"])
        assert result["status"]=="passed" and result["stdout"].strip()==case["expected"].strip()
    design={"components":["API","Cache","Database"],"data_stores":["Redis","PostgreSQL"],"delivery_flow":["Read cache","Load database on miss","Populate cache"],"failure_modes":["Cache outage","Hot key"],"scaling_strategy":"Partition keys, protect hot keys and apply load shedding under pressure.","tradeoffs":"A short TTL improves freshness but increases database load and cache churn."}
    with SessionLocal() as db:
        db.info["principal_id"] = "local"
        result=arena.submit_solution(db,"system-design-cache","python",__import__("json").dumps(design),"Cache-aside with bounded TTL and invalidation.","Protect against stampedes and fall back to the database.")
        assert result["status"]=="review_required" and result["score"]==100
        editorial=arena.editorial(db,"system-design-cache")
        assert editorial["pseudocode"] and editorial["flowchart"] and editorial["source"]=="curated-editorial-no-solution-code"


def test_resolved_incident_sessions_are_immutable():
    with TestClient(app) as client:
        session = client.post("/api/v1/engineering-arena/incidents/api-latency-001/sessions", json={}).json()
        evidence = ["api-logs", "api-db-metrics"]
        payload = {
            "evidence_refs": evidence,
            "hypothesis": "The release introduced repeated downstream lookups and increased connection pressure.",
            "root_cause": "The request handler performs a profile lookup for each order item, which multiplies service calls and occupies the connection pool.",
            "mitigation": "Disable the new enrichment path and roll back the release while implementing a batch lookup and pool saturation monitoring.",
            "validation": "Compare p95 latency, connection wait and request fan-out for at least fifteen minutes after rollback, then run load and regression tests.",
            "postmortem": "Impact: order requests experienced severe latency. Cause: per-item service fan-out. Response: rollback. Prevention: batch API, latency alerting and load-test coverage."
        }
        client.patch(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}", json={**payload,"status":"mitigated"})
        resolved = client.patch(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}", json={**payload,"status":"resolved"})
        assert resolved.status_code == 200
        changed = client.patch(f"/api/v1/engineering-arena/incidents/sessions/{session['id']}", json={"postmortem":"changed"})
        assert changed.status_code == 409
        assert client.get("/api/v1/engineering-arena/incidents/sessions").status_code == 200

def test_multiple_refunds_reconcile_to_full_refund_without_duplicate_ledger_entries(monkeypatch):
    import hashlib, hmac, json, uuid
    from app.config import settings
    from app.db import SessionLocal
    from app.models import BusinessLedgerEntry, Resource
    suffix = uuid.uuid4().hex[:12]
    order_id = "order_full_refund_" + suffix
    payment_id = "pay_full_refund_" + suffix
    first_refund = "rfnd_first_" + suffix
    second_refund = "rfnd_second_" + suffix
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "full-refund-hook-secret")
    with SessionLocal() as db:
        db.add(Resource(owner_id="local", resource_type="payment", title="Full refund reconciliation",
            status="completed", payload={
                "provider": "razorpay", "order_id": order_id, "payment_id": payment_id,
                "amount": 5000, "payment_status": "paid", "refunded_amount": 0,
                "refunds": [
                    {"refund_id": first_refund, "amount": 2000, "status": "pending"},
                    {"refund_id": second_refund, "amount": 3000, "status": "pending"},
                ],
            }))
        db.commit()

    def send_refund_event(client, refund_id, amount, event_id):
        body = json.dumps({"event": "refund.processed", "payload": {"refund": {"entity": {
            "id": refund_id, "payment_id": payment_id, "amount": amount, "status": "processed"
        }}}}).encode()
        signature = hmac.new(b"full-refund-hook-secret", body, hashlib.sha256).hexdigest()
        return client.post("/api/v1/payments/razorpay/webhook", content=body, headers={
            "X-Razorpay-Signature": signature, "X-Razorpay-Event-Id": event_id
        })

    with TestClient(app) as client:
        first = send_refund_event(client, first_refund, 2000, "evt_full_refund_first_" + suffix)
        replay = send_refund_event(client, first_refund, 2000, "evt_full_refund_first_replay_" + suffix)
        second = send_refund_event(client, second_refund, 3000, "evt_full_refund_second_" + suffix)
        assert first.status_code == replay.status_code == second.status_code == 200
        assert first.json()["matched_refund_payment"] is True
        assert second.json()["matched_refund_payment"] is True

    with SessionLocal() as db:
        row = next(item for item in db.query(Resource).filter_by(resource_type="payment").all()
                   if item.payload.get("order_id") == order_id)
        assert row.payload["refunded_amount"] == 5000
        assert row.payload["payment_status"] == "refunded"
        assert row.status == "refunded"
        assert set(row.payload["processed_refund_ids"]) == {first_refund, second_refund}
        ledger = db.query(BusinessLedgerEntry).filter_by(
            owner_id="local", source="razorpay_refund"
        ).all()
        matching = [entry for entry in ledger if entry.external_ref in {first_refund, second_refund}]
        assert len(matching) == 2
        assert sum(entry.amount_minor for entry in matching) == 5000


def test_refund_webhook_amount_mismatch_requires_manual_reconciliation(monkeypatch):
    import hashlib, hmac, json, uuid
    from app.config import settings
    from app.db import SessionLocal
    from app.models import Resource
    suffix = uuid.uuid4().hex[:12]
    order_id = "order_refund_mismatch_" + suffix
    payment_id = "pay_refund_mismatch_" + suffix
    refund_id = "rfnd_refund_mismatch_" + suffix
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "refund-mismatch-secret")
    with SessionLocal() as db:
        db.add(Resource(owner_id="local", resource_type="payment", title="Refund mismatch",
            status="partially_refunded", payload={
                "provider": "razorpay", "order_id": order_id, "payment_id": payment_id,
                "amount": 5000, "payment_status": "partially_refunded", "refunded_amount": 1000,
                "refunds": [{"refund_id": refund_id, "amount": 1000, "status": "pending"}],
            }))
        db.commit()
    body = json.dumps({"event": "refund.processed", "payload": {"refund": {"entity": {
        "id": refund_id, "payment_id": payment_id, "amount": 2000, "status": "processed"
    }}}}).encode()
    signature = hmac.new(b"refund-mismatch-secret", body, hashlib.sha256).hexdigest()
    with TestClient(app) as client:
        response = client.post("/api/v1/payments/razorpay/webhook", content=body, headers={
            "X-Razorpay-Signature": signature, "X-Razorpay-Event-Id": "evt_refund_mismatch_" + suffix
        })
        assert response.status_code == 200
        assert response.json()["matched_refund_payment"] is True
    with SessionLocal() as db:
        row = next(item for item in db.query(Resource).filter_by(resource_type="payment").all()
                   if item.payload.get("order_id") == order_id)
        assert row.status == "review_required"
        assert row.payload["payment_status"] == "refund_mismatch"
        assert row.payload["refunded_amount"] == 1000

