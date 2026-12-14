"""Concurrency-safe reservation and reconciliation for provider refunds."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BusinessLedgerEntry, PaymentRefundRequest, Resource


OUTSTANDING_REFUND_STATES = ("requested", "pending", "unknown", "review_required")


def _payment_for_order(db: Session, owner_id: str, order_id: str, *, lock: bool) -> Resource | None:
    statement = select(Resource).where(
        Resource.owner_id == owner_id,
        Resource.resource_type == "payment",
        Resource.payload["order_id"].as_string() == order_id,
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def reserve_refund_request(
    db: Session,
    *,
    owner_id: str,
    order_id: str,
    idempotency_key: str,
    amount_inr: int | None,
) -> tuple[PaymentRefundRequest, Resource, bool]:
    """Lock the payment, reserve remaining balance and persist an idempotent request."""
    existing = db.scalar(select(PaymentRefundRequest).where(
        PaymentRefundRequest.owner_id == owner_id,
        PaymentRefundRequest.idempotency_key == idempotency_key,
    ))
    if existing is not None:
        payment = db.get(Resource, existing.payment_resource_id)
        if payment is None or payment.payload.get("order_id") != order_id:
            raise HTTPException(409, "Idempotency key was already used for another payment.")
        if amount_inr is not None and existing.amount_minor != amount_inr * 100:
            raise HTTPException(409, "Idempotency key was already used with a different refund amount.")
        return existing, payment, True

    payment = _payment_for_order(db, owner_id, order_id, lock=True)
    if payment is None:
        raise HTTPException(404, "Payment order not found.")
    if payment.payload.get("payment_status") not in {"paid", "partially_refunded"} or not payment.payload.get("payment_id"):
        raise HTTPException(409, "Only captured payments can be refunded.")

    # Recheck after acquiring the payment row lock. A concurrent request using
    # the same key may have committed while this transaction waited.
    existing = db.scalar(select(PaymentRefundRequest).where(
        PaymentRefundRequest.owner_id == owner_id,
        PaymentRefundRequest.idempotency_key == idempotency_key,
    ))
    if existing is not None:
        if existing.payment_resource_id != payment.id or (
            amount_inr is not None and existing.amount_minor != amount_inr * 100
        ):
            raise HTTPException(409, "Idempotency key was already used for a different refund.")
        return existing, payment, True

    requests = db.scalars(select(PaymentRefundRequest).where(
        PaymentRefundRequest.owner_id == owner_id,
        PaymentRefundRequest.payment_resource_id == payment.id,
    ).with_for_update()).all()
    outstanding = sum(
        int(item.amount_minor)
        for item in requests
        if item.status in OUTSTANDING_REFUND_STATES
    )
    known_provider_ids = {item.provider_refund_id for item in requests if item.provider_refund_id}
    known_idempotency_keys = {item.idempotency_key for item in requests}
    legacy_pending = sum(
        int(item.get("amount", 0) or 0)
        for item in payment.payload.get("refunds", [])
        if item.get("status") in {"requested", "created", "pending", "unknown"}
        and item.get("refund_id") not in known_provider_ids
        and item.get("idempotency_key") not in known_idempotency_keys
    )

    total = int(payment.payload.get("amount", 0) or 0)
    refunded = int(payment.payload.get("refunded_amount", 0) or 0)
    remaining = total - refunded - outstanding - legacy_pending
    amount_minor = amount_inr * 100 if amount_inr is not None else remaining
    if amount_minor < 1 or amount_minor > remaining:
        raise HTTPException(400, "Refund amount exceeds the remaining captured amount after pending reservations.")

    request = PaymentRefundRequest(
        owner_id=owner_id,
        payment_resource_id=payment.id,
        payment_id=payment.payload["payment_id"],
        idempotency_key=idempotency_key,
        amount_minor=amount_minor,
        status="requested",
    )
    db.add(request)
    try:
        db.commit()
    except Exception:
        db.rollback()
        # A unique owner/key constraint is the final arbiter if an unexpected
        # transaction path races the payment-row lock.
        existing = db.scalar(select(PaymentRefundRequest).where(
            PaymentRefundRequest.owner_id == owner_id,
            PaymentRefundRequest.idempotency_key == idempotency_key,
        ))
        if existing is not None:
            payment = db.get(Resource, existing.payment_resource_id)
            if payment is not None:
                return existing, payment, True
        raise
    db.refresh(request)
    return request, payment, False


def complete_refund_request(db: Session, request_id: int, result: dict) -> PaymentRefundRequest:
    """Attach provider identity and immediately account for already-processed refunds."""
    # Read the immutable payment FK first, then lock payment -> refund request.
    # Webhooks use the same lock order, preventing a payment/refund deadlock.
    request_probe = db.scalar(select(PaymentRefundRequest).where(
        PaymentRefundRequest.id == request_id
    ))
    if request_probe is None:
        raise HTTPException(404, "Refund reservation was not found.")
    payment = db.scalar(select(Resource).where(
        Resource.id == request_probe.payment_resource_id
    ).with_for_update())
    if payment is None:
        raise HTTPException(409, "The payment record is missing; refund requires manual reconciliation.")
    request = db.scalar(select(PaymentRefundRequest).where(
        PaymentRefundRequest.id == request_id
    ).with_for_update())
    if request is None:
        raise HTTPException(404, "Refund reservation was not found.")
    if result.get("payment_id") != request.payment_id or result.get("amount") != request.amount_minor or not result.get("id"):
        request.status = "review_required"
        request.provider_status = "mismatch"
        db.commit()
        raise HTTPException(502, "Razorpay refund response does not match the reserved payment and amount.")

    if request.provider_refund_id and request.provider_refund_id != result["id"]:
        request.status = "review_required"
        request.provider_status = "provider_id_mismatch"
        db.commit()
        raise HTTPException(409, "Refund reservation is already linked to a different provider refund.")

    request.provider_refund_id = result["id"]
    provider_status = str(result.get("status", "pending")).lower()
    # A signed webhook may have committed before the synchronous provider
    # response is handled. Never let a stale response downgrade terminal state.
    if request.status == "processed":
        provider_status = "processed"
    elif request.status == "failed" and provider_status != "processed":
        provider_status = "failed"
    elif request.status == "review_required":
        provider_status = "review_required"
    request.provider_status = provider_status
    request.status = (
        "processed" if provider_status == "processed"
        else "failed" if provider_status == "failed"
        else "review_required" if provider_status == "review_required"
        else "pending"
    )

    refunds = list(payment.payload.get("refunds", []))
    refund_item = {
        "refund_id": result["id"],
        "idempotency_key": request.idempotency_key,
        "amount": request.amount_minor,
        "status": provider_status,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    found = False
    for index, item in enumerate(refunds):
        if item.get("idempotency_key") == request.idempotency_key or item.get("refund_id") == result["id"]:
            refunds[index] = {**item, **refund_item}
            found = True
            break
    if not found:
        refunds.append(refund_item)

    payload = {**payment.payload, "refunds": refunds, "last_refund_id": result["id"]}
    if provider_status == "processed":
        processed = list(payload.get("processed_refund_ids", []))
        if result["id"] not in processed:
            payload["refunded_amount"] = int(payload.get("refunded_amount", 0)) + request.amount_minor
            processed.append(result["id"])
        payload["processed_refund_ids"] = processed
        payload["payment_status"] = "refunded" if payload["refunded_amount"] >= int(payload.get("amount", 0)) else "partially_refunded"
        payment.status = payload["payment_status"]
        ledger = db.scalar(select(BusinessLedgerEntry).where(
            BusinessLedgerEntry.owner_id == request.owner_id,
            BusinessLedgerEntry.source == "razorpay_refund",
            BusinessLedgerEntry.external_ref == result["id"],
        ))
        if not ledger:
            db.add(BusinessLedgerEntry(
                owner_id=request.owner_id,
                entry_type="refund",
                amount_minor=request.amount_minor,
                currency="INR",
                category="refund",
                description="Refund " + str(result["id"]),
                source="razorpay_refund",
                external_ref=result["id"],
                occurred_at=datetime.now(timezone.utc),
            ))
    elif provider_status == "failed":
        payload["last_refund_status"] = "failed"
    payment.payload = payload
    db.commit()
    db.refresh(request)
    return request


def mark_refund_request_unknown(db: Session, request_id: int, *, provider_status: str = "unknown") -> None:
    request = db.scalar(select(PaymentRefundRequest).where(
        PaymentRefundRequest.id == request_id
    ).with_for_update())
    if request is not None and request.status not in {"processed", "failed", "review_required"}:
        request.status = "unknown"
        request.provider_status = provider_status[:24]
        db.commit()


def mark_refund_request_failed(db: Session, request_id: int, *, provider_status: str = "rejected") -> None:
    request = db.scalar(select(PaymentRefundRequest).where(
        PaymentRefundRequest.id == request_id
    ).with_for_update())
    if request is not None and request.status not in {"processed", "pending", "review_required"}:
        request.status = "failed"
        request.provider_status = provider_status[:24]
        db.commit()
