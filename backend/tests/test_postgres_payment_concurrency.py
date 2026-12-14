"""Real PostgreSQL concurrency tests for refund reservations and idempotency."""
from __future__ import annotations

import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session as SQLAlchemySession

from app.db import SessionLocal
from app.models import PaymentRefundRequest, Resource, UserIdentity
from app.payments import reserve_refund_request


@pytest.fixture
def pg_refund_session_factory():
    url = os.getenv("TEST_POSTGRES_PAYMENT_CONCURRENCY_DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgresql+")):
        pytest.skip("DB-07 requires PostgreSQL")
    engine = create_engine(url, pool_pre_ping=True, pool_size=12, max_overflow=4, pool_timeout=10)
    previous_bind = SessionLocal.kw.get("bind")
    SessionLocal.configure(bind=engine)
    try:
        yield SessionLocal
    finally:
        SessionLocal.configure(bind=previous_bind)
        engine.dispose()


def _seed_payment(session_factory):
    suffix = uuid.uuid4().hex[:12]
    owner_id = "db07_" + suffix
    order_id = "order_db07_" + suffix
    payment_id = "pay_db07_" + suffix
    with session_factory() as db:
        db.add(UserIdentity(id=owner_id, handle=owner_id, display_name="DB-07 concurrency test"))
        db.commit()
    with session_factory() as db:
        db.info["principal_id"] = owner_id
        payment = Resource(
            owner_id=owner_id,
            resource_type="payment",
            title="Concurrency test payment",
            status="completed",
            payload={
                "provider": "razorpay",
                "order_id": order_id,
                "payment_id": payment_id,
                "amount": 10000,
                "payment_status": "paid",
                "refunded_amount": 0,
                "refunds": [],
            },
        )
        db.add(payment)
        db.commit()
        payment_id_row = payment.id
    return owner_id, order_id, payment_id_row


def _cleanup(session_factory, owner_id: str, payment_resource_id: int):
    with session_factory() as db:
        db.execute(delete(PaymentRefundRequest).where(PaymentRefundRequest.owner_id == owner_id))
        db.execute(delete(Resource).where(Resource.id == payment_resource_id))
        db.execute(delete(UserIdentity).where(UserIdentity.id == owner_id))
        db.commit()


def test_concurrent_refund_reservations_cannot_overcommit_payment(pg_refund_session_factory):
    session_factory = pg_refund_session_factory
    owner_id, order_id, payment_resource_id = _seed_payment(session_factory)
    barrier = Barrier(2)

    def reserve(index: int):
        with session_factory() as db:
            db.info["principal_id"] = owner_id
            barrier.wait(timeout=10)
            try:
                request, _payment, idempotent = reserve_refund_request(
                    db,
                    owner_id=owner_id,
                    order_id=order_id,
                    idempotency_key=f"db07-reserve-{index}-" + uuid.uuid4().hex[:16],
                    amount_inr=70,
                )
                return ("reserved", request.id, idempotent)
            except HTTPException as exc:
                db.rollback()
                return ("rejected", exc.status_code, False)

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(reserve, (1, 2)))
        assert sum(item[0] == "reserved" for item in results) == 1
        assert sum(item[0] == "rejected" and item[1] == 400 for item in results) == 1
        with session_factory() as db:
            requests = db.scalars(select(PaymentRefundRequest).where(
                PaymentRefundRequest.owner_id == owner_id,
                PaymentRefundRequest.payment_resource_id == payment_resource_id,
            )).all()
            assert len(requests) == 1
            assert requests[0].amount_minor == 7000
            assert requests[0].status == "requested"
    finally:
        _cleanup(session_factory, owner_id, payment_resource_id)


def test_concurrent_same_idempotency_key_creates_one_reservation(pg_refund_session_factory):
    session_factory = pg_refund_session_factory
    owner_id, order_id, payment_resource_id = _seed_payment(session_factory)
    barrier = Barrier(2)
    key = "db07-same-request-" + uuid.uuid4().hex[:16]

    def reserve(_index: int):
        with session_factory() as db:
            db.info["principal_id"] = owner_id
            barrier.wait(timeout=10)
            request, _payment, idempotent = reserve_refund_request(
                db,
                owner_id=owner_id,
                order_id=order_id,
                idempotency_key=key,
                amount_inr=25,
            )
            return request.id, idempotent

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(reserve, (1, 2)))
        assert results[0][0] == results[1][0]
        assert sorted(item[1] for item in results) == [False, True]
        with session_factory() as db:
            requests = db.scalars(select(PaymentRefundRequest).where(
                PaymentRefundRequest.owner_id == owner_id,
                PaymentRefundRequest.idempotency_key == key,
            )).all()
            assert len(requests) == 1
            assert requests[0].amount_minor == 2500
    finally:
        _cleanup(session_factory, owner_id, payment_resource_id)


def test_concurrent_capture_webhooks_post_one_ledger_entry(pg_refund_session_factory, monkeypatch):
    import asyncio
    import hashlib
    import hmac
    import json
    from concurrent.futures import ThreadPoolExecutor
    from sqlalchemy import func
    from app.config import settings
    from app.models import BusinessLedgerEntry, PaymentWebhookEvent
    import app.main as main_module

    session_factory = pg_refund_session_factory
    owner_id, order_id, payment_resource_id = _seed_payment(session_factory)
    payment_id = "pay_" + order_id[len("order_"):]
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "db07-webhook-secret")

    def invoke(event_id: str):
        body = json.dumps({
            "event": "payment.captured",
            "payload": {"payment": {"entity": {
                "id": payment_id, "order_id": order_id, "status": "captured",
                "amount": 10000, "currency": "INR",
            }}},
        }).encode()
        signature = hmac.new(b"db07-webhook-secret", body, hashlib.sha256).hexdigest()

        class FakeRequest:
            headers = {
                "X-Razorpay-Signature": signature,
                "X-Razorpay-Event-Id": event_id,
            }

            async def body(self):
                return body

        with session_factory() as db:
            db.info["principal_id"] = owner_id
            return asyncio.run(main_module.razorpay_webhook(FakeRequest(), db))

    event_a = "evt_db07_a_" + uuid.uuid4().hex[:12]
    event_b = "evt_db07_b_" + uuid.uuid4().hex[:12]
    duplicate_event = "evt_db07_same_" + uuid.uuid4().hex[:12]
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            distinct_results = list(executor.map(invoke, (event_a, event_b)))
        assert all(result["accepted"] for result in distinct_results)
        with ThreadPoolExecutor(max_workers=2) as executor:
            duplicate_results = list(executor.map(invoke, (duplicate_event, duplicate_event)))
        assert sum(bool(result["idempotent"]) for result in duplicate_results) == 1

        with session_factory() as db:
            ledger_count = db.scalar(select(func.count()).select_from(BusinessLedgerEntry).where(
                BusinessLedgerEntry.owner_id == owner_id,
                BusinessLedgerEntry.source == "razorpay",
                BusinessLedgerEntry.external_ref == payment_id,
            ))
            event_count = db.scalar(select(func.count()).select_from(PaymentWebhookEvent).where(
                PaymentWebhookEvent.payment_id == payment_id,
            ))
        assert ledger_count == 1
        assert event_count == 3
    finally:
        with session_factory() as db:
            db.execute(delete(BusinessLedgerEntry).where(BusinessLedgerEntry.owner_id == owner_id))
            db.execute(delete(PaymentWebhookEvent).where(PaymentWebhookEvent.payment_id == payment_id))
            db.commit()
        _cleanup(session_factory, owner_id, payment_resource_id)
