from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app.main import app
from app.db import SessionLocal
from app.models import ActivityEvent, BusinessLedgerEntry, Notification, Resource
from app.security import consume_shared_rate_limit


def test_business_ledger_is_idempotent_and_currency_safe():
    with TestClient(app) as client:
        body = {"entry_type": "income", "amount_minor": 125000, "currency": "INR",
                "category": "consulting", "description": "Project milestone",
                "idempotency_key": "project-milestone-01"}
        first = client.post("/api/v1/business/ledger", json=body)
        second = client.post("/api/v1/business/ledger", json=body)
        assert first.status_code == 201 and second.status_code == 201
        assert first.json()["id"] == second.json()["id"]
        assert second.json()["idempotent"] is True
        expense = client.post("/api/v1/business/ledger", json={
            "entry_type": "expense", "amount_minor": 25000, "currency": "INR",
            "category": "software", "description": "Hosting",
            "idempotency_key": "hosting-expense-01"})
        assert expense.status_code == 201
        usd = client.post("/api/v1/business/ledger", json={
            "entry_type": "expense", "amount_minor": 300, "currency": "USD",
            "category": "tools", "description": "USD tool charge",
            "idempotency_key": "usd-tool-charge-" + uuid.uuid4().hex})
        assert usd.status_code == 201
        summary = client.get("/api/v1/business/summary").json()
        currencies = {item["currency"]: item for item in summary["currencies"]}
        inr = currencies["INR"]
        assert inr["income_minor"] == 125000
        assert inr["expense_minor"] == 25000
        assert inr["net_minor"] == 100000
        assert currencies["USD"]["income_minor"] == 0
        assert currencies["USD"]["expense_minor"] == 300
        assert currencies["USD"]["net_minor"] == -300


def test_invoice_lifecycle_posts_income_once():
    with TestClient(app) as client:
        created = client.post("/api/v1/business/invoices", json={
            "client_name": "Example Client", "currency": "INR",
            "items": [{"description": "Implementation", "quantity": 2, "unit_amount_minor": 50000}],
            "notes": "Internal draft invoice"})
        assert created.status_code == 201
        invoice = created.json()
        assert invoice["amount_minor"] == 100000
        assert invoice["status"] == "draft"
        assert client.post(f"/api/v1/business/invoices/{invoice['id']}/transition",
                           json={"status": "paid"}).status_code == 409
        assert client.post(f"/api/v1/business/invoices/{invoice['id']}/transition",
                           json={"status": "issued"}).status_code == 200
        paid = client.post(f"/api/v1/business/invoices/{invoice['id']}/transition",
                           json={"status": "paid"})
        assert paid.status_code == 200
        duplicate = client.post(f"/api/v1/business/invoices/{invoice['id']}/transition",
                                json={"status": "paid"})
        assert duplicate.json()["idempotent"] is True
        summary = client.get("/api/v1/business/summary").json()
        inr = next(item for item in summary["currencies"] if item["currency"] == "INR")
        assert inr["income_minor"] == 100000


def test_personal_analytics_uses_only_consented_evidence():
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(ActivityEvent(owner_id="local", source="academy", activity_type="assessment",
            action="quiz_submitted", outcome="passed", skill_tags=["arrays"], score=88,
            difficulty="medium", occurred_at=now, idempotency_key="analytics-test-assessment"))
        db.add(ActivityEvent(owner_id="local", source="daily_os", activity_type="focus",
            action="focus_session_completed", outcome="completed", skill_tags=[],
            duration_seconds=1800, occurred_at=now, idempotency_key="analytics-test-focus"))
        db.commit()
    with TestClient(app) as client:
        response = client.get("/api/v1/analytics/personal?days=30")
        assert response.status_code == 200
        data = response.json()
        assert data["consent"]["analytics_enabled"] is True
        assert data["evidence"]["event_count"] == 2
        assert data["focus"]["completed_minutes"] == 30
        assert data["skill_evidence"][0]["skill"] == "arrays"
        assert data["skill_evidence"][0]["mean_score"] == 88


def test_notification_scheduler_is_tenant_scoped_and_idempotent():
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.info["principal_id"] = "local"
        reminder = Resource(resource_type="reminder", title="Review arrays", status="active",
            payload={"due_at": (now - timedelta(minutes=2)).isoformat(), "message": "Review the arrays lesson", "notified": False})
        scheduled = Notification(owner_id="local", event_key="scheduled-test:" + uuid.uuid4().hex,
            category="learning", title="Practice", message="Start the practice set",
            status="scheduled", scheduled_at=now - timedelta(minutes=1))
        db.add_all([reminder, scheduled])
        db.commit()
        from app.proactive import process_due_notifications
        first = process_due_notifications(db, "local", now)
        db.commit()
        second = process_due_notifications(db, "local", now)
        db.commit()
        assert first["reminders_materialized"] == 1
        assert first["scheduled_delivered"] == 1
        assert second == {"reminders_materialized": 0, "scheduled_delivered": 0}
        rows = db.query(Notification).filter(Notification.owner_id == "local").all()
        assert sum(row.event_key.startswith("reminder:") for row in rows) == 1
        assert all(row.status == "delivered" for row in rows if row.event_key.startswith("scheduled-test:"))


def test_proactive_api_enforces_scheduled_read_state_and_snooze():
    with TestClient(app) as client:
        scheduled = client.post("/api/v1/proactive/notifications", json={
            "title": "Study review", "message": "Review yesterday's concepts",
            "category": "learning", "scheduled_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "idempotency_key": "study-review-unique-01"})
        assert scheduled.status_code == 201
        assert client.post(f"/api/v1/proactive/notifications/{scheduled.json()['id']}/read").status_code == 409
        assert client.post(f"/api/v1/proactive/notifications/{scheduled.json()['id']}/snooze").status_code == 409
        assert client.get("/api/v1/proactive/summary").json()["scheduled"] == 1


def test_shared_rate_limit_is_atomic_and_database_backed():
    key = "test-client-" + uuid.uuid4().hex
    assert consume_shared_rate_limit(key, 2, 60, now=1_800_000_000) is True
    assert consume_shared_rate_limit(key, 2, 60, now=1_800_000_001) is True
    assert consume_shared_rate_limit(key, 2, 60, now=1_800_000_002) is False


def test_mutating_requests_write_owner_scoped_audit_metadata():
    with TestClient(app) as client:
        created = client.post("/api/v1/resources/goal", json={"title": "Audit target", "payload": {"progress": 0}})
        assert created.status_code == 200
        audit = client.get("/api/v1/security/audit?limit=20")
        assert audit.status_code == 200
        assert any(row["method"] == "POST" and row["route"] == "/api/v1/resources/goal"
                   and row["status_code"] == 200 for row in audit.json())
        assert "request_id" in audit.json()[0]
        assert client.get("/ready").json()["status"] == "ready"


def test_logout_revokes_all_previously_issued_principal_tokens(monkeypatch):
    from app.config import settings
    from app.security import issue_principal_token
    monkeypatch.setattr(settings, "principal_token_secret", "R" * 48)
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    token = issue_principal_token("local", token_version=0)
    headers = {"Authorization": "Bearer " + token}
    with TestClient(app) as client:
        assert client.get("/api/v1/status", headers=headers).status_code == 200
        revoked = client.post("/api/v1/auth/logout", headers=headers)
        assert revoked.status_code == 200 and revoked.json()["revoked"] is True
        assert client.get("/api/v1/status", headers=headers).status_code == 401
        rotated = client.post("/api/v1/auth/tokens/rotate", json={"handle": "local"},
            headers={"Authorization": "Bearer " + "M" * 48})
        assert rotated.status_code == 200
        fresh_headers = {"Authorization": "Bearer " + rotated.json()["access_token"]}
        assert client.get("/api/v1/status", headers=fresh_headers).status_code == 200


def test_subscription_charge_webhook_reconciles_recurring_revenue_once(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "recurring-hook-secret")
    subscription_id = "sub_" + uuid.uuid4().hex[:14]
    payment_id = "pay_" + uuid.uuid4().hex[:14]
    with SessionLocal() as db:
        db.add(Resource(owner_id="local", resource_type="payment_subscription", title="Recurring plan",
            status="created", payload={"subscription_id": subscription_id, "plan_id": "plan_monthly"}))
        db.commit()
    body = json.dumps({"event": "subscription.charged", "payload": {
        "payment": {"entity": {"id": payment_id, "amount": 19900, "currency": "INR"}},
        "subscription": {"entity": {"id": subscription_id, "current_start": 1800000000}}
    }}).encode()
    signature = hmac.new(b"recurring-hook-secret", body, hashlib.sha256).hexdigest()
    with TestClient(app) as client:
        for event_id in ["evt_" + uuid.uuid4().hex[:14], "evt_" + uuid.uuid4().hex[:14]]:
            response = client.post("/api/v1/payments/razorpay/webhook", content=body,
                headers={"X-Razorpay-Signature": signature, "X-Razorpay-Event-Id": event_id,
                         "Content-Type": "application/json"})
            assert response.status_code == 200
            assert response.json()["matched_subscription"] is True
        summary = client.get("/api/v1/business/summary").json()
        inr = next(item for item in summary["currencies"] if item["currency"] == "INR")
        assert inr["income_minor"] == 19900
        assert summary["subscriptions"]["active_count"] == 1
        assert summary["subscriptions"]["trailing_30d_recurring_income"] == [{"currency": "INR", "amount_minor": 19900}]


def test_goal_deadline_proactive_nudge_is_generated_once():
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.info["principal_id"] = "local"
        goal = Resource(resource_type="goal", title="Finish graph algorithms", status="active",
            payload={"deadline": (now - timedelta(hours=1)).isoformat(), "progress": 65})
        db.add(goal)
        db.commit()
        from app.proactive import process_due_notifications
        process_due_notifications(db, "local", now)
        db.commit()
        process_due_notifications(db, "local", now)
        db.commit()
        rows = db.query(Notification).filter(Notification.category == "goal").all()
        assert len(rows) == 1
        assert rows[0].status == "delivered"
        assert "Finish graph algorithms" in rows[0].message


def test_subscription_usage_limits_are_reported_and_enforced():
    with SessionLocal() as db:
        db.add(Resource(owner_id="local", resource_type="payment_subscription", title="Quota plan",
            status="active", payload={"subscription_id": "sub_quota_test", "plan_id": "plan_quota"}))
        db.commit()
    with TestClient(app) as client:
        baseline = client.get("/api/v1/business/usage").json()["usage"]
        limits = {"workspaces_total": baseline["workspaces_total"]["used"] + 1,
                  "tasks_per_month": baseline["tasks_per_month"]["used"] + 1,
                  "creator_drafts_per_month": baseline["creator_drafts_per_month"]["used"] + 1}
        configured = client.put("/api/v1/business/subscriptions/sub_quota_test/usage-limits", json={"limits": limits})
        assert configured.status_code == 200
        usage = client.get("/api/v1/business/usage").json()
        assert usage["limits"]["workspaces_total"] == limits["workspaces_total"]
        workspace = client.post("/api/v1/productivity/workspaces", json={"title": "Quota workspace"})
        assert workspace.status_code == 200
        blocked_workspace = client.post("/api/v1/productivity/workspaces", json={"title": "Second workspace"})
        assert blocked_workspace.status_code == 429
        workspace_id = workspace.json()["id"]
        task = client.post(f"/api/v1/productivity/workspaces/{workspace_id}/tasks", json={"title": "First task"})
        assert task.status_code == 200
        blocked_task = client.post(f"/api/v1/productivity/workspaces/{workspace_id}/tasks", json={"title": "Second task"})
        assert blocked_task.status_code == 429
        draft = client.post("/api/v1/productivity/creator/drafts", json={"title": "First draft"})
        assert draft.status_code == 200
        blocked_draft = client.post("/api/v1/productivity/creator/drafts", json={"title": "Second draft"})
        assert blocked_draft.status_code == 429
        usage = client.get("/api/v1/business/usage").json()
        assert usage["usage"]["workspaces_total"]["used"] == limits["workspaces_total"]
        assert usage["usage"]["tasks_per_month"]["used"] == limits["tasks_per_month"]
        assert usage["usage"]["creator_drafts_per_month"]["used"] == limits["creator_drafts_per_month"]



def test_manual_ledger_rejects_idempotency_key_reuse_with_different_payload():
    key = "ledger-conflict-" + uuid.uuid4().hex
    body = {
        "entry_type": "income",
        "amount_minor": 25000,
        "currency": "INR",
        "category": "consulting",
        "description": "First milestone",
        "idempotency_key": key,
    }
    with TestClient(app) as client:
        first = client.post("/api/v1/business/ledger", json=body)
        replay = client.post("/api/v1/business/ledger", json=body)
        conflict = client.post("/api/v1/business/ledger", json={**body, "amount_minor": 50000})
        assert first.status_code == 201
        assert replay.status_code == 201 and replay.json()["idempotent"] is True
        assert conflict.status_code == 409
        rows = client.get("/api/v1/business/ledger").json()
        matching = [row for row in rows if row["description"] == "First milestone"]
        assert len(matching) == 1
        assert matching[0]["amount_minor"] == 25000


def test_scheduler_delivery_claim_is_safe_against_stale_workers():
    now = datetime.now(timezone.utc)
    event_key = "concurrent-scheduler-" + uuid.uuid4().hex
    with SessionLocal() as seed:
        seed.info["principal_id"] = "local"
        row = Notification(
            owner_id="local",
            event_key=event_key,
            category="learning",
            title="Concurrent delivery",
            message="Only one scheduler should claim this",
            status="scheduled",
            scheduled_at=now - timedelta(minutes=1),
            attempts=0,
        )
        seed.add(row)
        seed.commit()
        notification_id = row.id

    from app.proactive import _claim_scheduled_notification

    # Two independent workers can both observe the candidate before either
    # claims it. Replaying the stale candidate after the first commit must lose.
    with SessionLocal() as observer_a:
        observer_a.info["principal_id"] = "local"
        candidate_a = observer_a.get(Notification, notification_id)
        assert candidate_a is not None
    with SessionLocal() as observer_b:
        observer_b.info["principal_id"] = "local"
        candidate_b = observer_b.get(Notification, notification_id)
        assert candidate_b is not None
    assert candidate_a.id == candidate_b.id

    with SessionLocal() as worker_a:
        assert _claim_scheduled_notification(worker_a, notification_id, "local", now) is True
        worker_a.commit()
    with SessionLocal() as worker_b:
        assert _claim_scheduled_notification(worker_b, notification_id, "local", now) is False
        worker_b.commit()

    with SessionLocal() as verify:
        verify.info["principal_id"] = "local"
        delivered = verify.get(Notification, notification_id)
        assert delivered.status == "delivered"
        assert delivered.attempts == 1



def test_stage5_business_analytics_and_notifications_are_principal_scoped(monkeypatch):
    from sqlalchemy import select
    from app.config import settings
    from app.models import ActivityConsent, UserIdentity

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    suffix = uuid.uuid4().hex[:12]
    alpha_id, beta_id = "s5-alpha-" + suffix, "s5-beta-" + suffix
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id=alpha_id, handle=alpha_id, display_name="Stage 5 Alpha"),
            UserIdentity(id=beta_id, handle=beta_id, display_name="Stage 5 Beta"),
        ])
        db.commit()
        db.add_all([
            BusinessLedgerEntry(owner_id=alpha_id, entry_type="income", amount_minor=11100,
                currency="INR", category="alpha", description="Alpha private revenue",
                source="manual", external_ref="alpha-" + suffix, occurred_at=now),
            BusinessLedgerEntry(owner_id=beta_id, entry_type="income", amount_minor=22200,
                currency="INR", category="beta", description="Beta private revenue",
                source="manual", external_ref="beta-" + suffix, occurred_at=now),
            Resource(owner_id=alpha_id, resource_type="business_invoice", title="Alpha invoice",
                status="issued", payload={"invoice_number": "A-" + suffix, "amount_minor": 11100, "currency": "INR"}),
            Resource(owner_id=beta_id, resource_type="business_invoice", title="Beta invoice",
                status="issued", payload={"invoice_number": "B-" + suffix, "amount_minor": 22200, "currency": "INR"}),
            Notification(owner_id=alpha_id, event_key="alpha-" + suffix, category="learning",
                title="Alpha notice", message="Private alpha notice", status="delivered", scheduled_at=now),
            Notification(owner_id=beta_id, event_key="beta-" + suffix, category="learning",
                title="Beta notice", message="Private beta notice", status="delivered", scheduled_at=now),
            ActivityConsent(owner_id=alpha_id, analytics_enabled=True, retention_days=90, policy_version="1"),
            ActivityConsent(owner_id=beta_id, analytics_enabled=True, retention_days=90, policy_version="1"),
            ActivityEvent(owner_id=alpha_id, source="academy", activity_type="assessment",
                action="alpha-assessment", outcome="passed", skill_tags=["alpha-skill"], score=91,
                difficulty="intermediate", occurred_at=now, idempotency_key="alpha-" + suffix),
            ActivityEvent(owner_id=beta_id, source="academy", activity_type="assessment",
                action="beta-assessment", outcome="passed", skill_tags=["beta-skill"], score=72,
                difficulty="intermediate", occurred_at=now, idempotency_key="beta-" + suffix),
        ])
        db.commit()
        alpha_invoice = db.scalar(select(Resource).where(Resource.owner_id == alpha_id,
            Resource.resource_type == "business_invoice"))
        beta_invoice = db.scalar(select(Resource).where(Resource.owner_id == beta_id,
            Resource.resource_type == "business_invoice"))
        alpha_notice = db.scalar(select(Notification).where(Notification.owner_id == alpha_id))
        beta_notice = db.scalar(select(Notification).where(Notification.owner_id == beta_id))
        alpha_invoice_id, beta_invoice_id = alpha_invoice.id, beta_invoice.id
        alpha_notice_id, beta_notice_id = alpha_notice.id, beta_notice.id

    from app.security import issue_principal_token
    alpha_token, beta_token = issue_principal_token(alpha_id), issue_principal_token(beta_id)
    with TestClient(app) as client:
        alpha_headers = {"Authorization": "Bearer " + alpha_token}
        beta_headers = {"Authorization": "Bearer " + beta_token}

        alpha_ledger = client.get("/api/v1/business/ledger", headers=alpha_headers).json()
        beta_ledger = client.get("/api/v1/business/ledger", headers=beta_headers).json()
        assert [row["description"] for row in alpha_ledger] == ["Alpha private revenue"]
        assert [row["description"] for row in beta_ledger] == ["Beta private revenue"]

        alpha_invoices = client.get("/api/v1/business/invoices", headers=alpha_headers).json()
        beta_invoices = client.get("/api/v1/business/invoices", headers=beta_headers).json()
        assert [row["invoice_number"] for row in alpha_invoices] == ["A-" + suffix]
        assert [row["invoice_number"] for row in beta_invoices] == ["B-" + suffix]
        assert client.post(f"/api/v1/business/invoices/{beta_invoice_id}/transition",
            headers=alpha_headers, json={"status": "paid"}).status_code == 404

        alpha_notifications = client.get("/api/v1/proactive/notifications", headers=alpha_headers).json()
        beta_notifications = client.get("/api/v1/proactive/notifications", headers=beta_headers).json()
        assert [row["title"] for row in alpha_notifications] == ["Alpha notice"]
        assert [row["title"] for row in beta_notifications] == ["Beta notice"]
        assert client.post(f"/api/v1/proactive/notifications/{beta_notice_id}/read",
            headers=alpha_headers).status_code == 404

        alpha_analytics = client.get("/api/v1/analytics/personal?days=30", headers=alpha_headers).json()
        beta_analytics = client.get("/api/v1/analytics/personal?days=30", headers=beta_headers).json()
        assert alpha_analytics["evidence"]["event_count"] == 1
        assert beta_analytics["evidence"]["event_count"] == 1
        assert alpha_analytics["skill_evidence"][0]["skill"] == "alpha-skill"
        assert beta_analytics["skill_evidence"][0]["skill"] == "beta-skill"



def test_growth_insights_exposes_descriptive_trend_without_predictive_forecast():
    with TestClient(app) as client:
        response = client.get("/api/v1/analytics/growth")
        assert response.status_code == 200
        payload = response.json()
        assert payload["window_days"] == 14
        assert payload["trend"] in {"improving", "declining", "steady"}
        assert len(payload["activity"]) == 14
        assert "forecast" not in payload



def test_daily_os_export_is_scoped_and_respects_consent(monkeypatch):
    from app.config import settings
    from app.models import ActivityConsent, ActivityEvent, UserIdentity

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "E" * 48)
    suffix = uuid.uuid4().hex[:12]
    alpha_id, beta_id = "export-alpha-" + suffix, "export-beta-" + suffix
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id=alpha_id, handle=alpha_id, display_name="Export Alpha"),
            UserIdentity(id=beta_id, handle=beta_id, display_name="Export Beta"),
        ])
        db.commit()
        db.add_all([
            Resource(owner_id=alpha_id, resource_type="learner_profile", title="Alpha profile",
                status="active", payload={"configured": True, "display_name": "Export Alpha"}),
            Resource(owner_id=alpha_id, resource_type="learner_goal", title="Alpha goal",
                status="active", payload={"priority": "high"}),
            Resource(owner_id=beta_id, resource_type="learner_profile", title="Beta profile",
                status="active", payload={"configured": True, "display_name": "Export Beta"}),
            ActivityConsent(owner_id=alpha_id, analytics_enabled=True, retention_days=90, policy_version="test"),
            ActivityConsent(owner_id=beta_id, analytics_enabled=True, retention_days=90, policy_version="test"),
            ActivityEvent(owner_id=alpha_id, source="academy", activity_type="lesson",
                action="alpha-export-event", outcome="completed", skill_tags=["alpha"],
                occurred_at=now, idempotency_key="alpha-export-" + suffix),
            ActivityEvent(owner_id=beta_id, source="academy", activity_type="lesson",
                action="beta-export-event", outcome="completed", skill_tags=["beta"],
                occurred_at=now, idempotency_key="beta-export-" + suffix),
        ])
        db.commit()

    from app.security import issue_principal_token
    alpha_token, beta_token = issue_principal_token(alpha_id), issue_principal_token(beta_id)
    with TestClient(app) as client:
        alpha = client.get("/api/v1/daily-os/export",
            headers={"Authorization": "Bearer " + alpha_token})
        beta = client.get("/api/v1/daily-os/export",
            headers={"Authorization": "Bearer " + beta_token})
        assert alpha.status_code == beta.status_code == 200
        assert alpha.json()["profile"]["display_name"] == "Export Alpha"
        assert [goal["title"] for goal in alpha.json()["goals"]] == ["Alpha goal"]
        assert [event["action"] for event in alpha.json()["activity"]] == ["alpha-export-event"]
        assert [event["action"] for event in beta.json()["activity"]] == ["beta-export-event"]
        assert alpha.json()["activity_included"] is True
        assert "full account" in alpha.json()["limitations"][0]

        revoked = client.put("/api/v1/daily-os/consent",
            headers={"Authorization": "Bearer " + alpha_token},
            json={"analytics_enabled": False, "retention_days": 90, "policy_version": "test"})
        assert revoked.status_code == 200
        disabled_export = client.get("/api/v1/daily-os/export",
            headers={"Authorization": "Bearer " + alpha_token}).json()
        assert disabled_export["activity"] == []
        assert disabled_export["activity_included"] is False
        assert disabled_export["goals"][0]["title"] == "Alpha goal"
