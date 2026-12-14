"""Owner-scoped business ledger, invoice lifecycle and financial reporting."""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import BusinessLedgerEntry, Resource
from app.security import require_local_access, reject_secret_fields

router = APIRouter(prefix="/api/v1/business", tags=["Monetization & Business Intelligence"])


def utc_now():
    return datetime.now(timezone.utc)


class LedgerEntryInput(BaseModel):
    entry_type: Literal["income", "expense"]
    amount_minor: int = Field(gt=0, le=100_000_000_000)
    currency: str = Field(default="INR", pattern=r"^[A-Za-z]{3}$")
    category: str = Field(min_length=1, max_length=48, pattern=r"^[A-Za-z0-9 _-]+$")
    description: str = Field(min_length=1, max_length=240)
    occurred_at: datetime | None = None
    idempotency_key: str = Field(min_length=8, max_length=120)

    @field_validator("occurred_at")
    @classmethod
    def timezone_required(cls, value):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("occurred_at must include a timezone")
        return value


class InvoiceItem(BaseModel):
    description: str = Field(min_length=1, max_length=180)
    quantity: int = Field(ge=1, le=10000)
    unit_amount_minor: int = Field(ge=0, le=100_000_000_000)


class InvoiceInput(BaseModel):
    client_name: str = Field(min_length=1, max_length=160)
    client_email: str | None = Field(default=None, max_length=254)
    currency: str = Field(default="INR", pattern=r"^[A-Za-z]{3}$")
    items: list[InvoiceItem] = Field(min_length=1, max_length=40)
    due_at: datetime | None = None
    notes: str = Field(default="", max_length=2000)

    @field_validator("due_at")
    @classmethod
    def due_timezone_required(cls, value):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("due_at must include a timezone")
        return value


class InvoiceTransition(BaseModel):
    status: Literal["issued", "paid", "void"]


def _entry_view(row: BusinessLedgerEntry):
    return {"id": row.id, "entry_type": row.entry_type, "amount_minor": row.amount_minor,
            "currency": row.currency, "category": row.category, "description": row.description,
            "source": row.source, "external_ref": row.external_ref,
            "occurred_at": row.occurred_at.isoformat(), "created_at": row.created_at.isoformat()}


@router.get("/ledger")
def list_ledger(currency: str | None = Query(default=None, min_length=3, max_length=3),
                limit: int = Query(default=100, ge=1, le=500),
                db: Session = Depends(get_db), principal=Depends(require_local_access)):
    stmt = select(BusinessLedgerEntry).order_by(BusinessLedgerEntry.occurred_at.desc()).limit(limit)
    if currency:
        stmt = stmt.where(BusinessLedgerEntry.currency == currency.upper())
    return [_entry_view(row) for row in db.scalars(stmt).all()]


def _manual_entry_matches(existing: BusinessLedgerEntry, body: LedgerEntryInput) -> bool:
    """An idempotency key may replay the same operation, not mutate its meaning."""
    if (
        existing.entry_type != body.entry_type
        or existing.amount_minor != body.amount_minor
        or existing.currency != body.currency.upper()
        or existing.category != body.category.strip()
        or existing.description != body.description.strip()
    ):
        return False
    if body.occurred_at is not None:
        stored = existing.occurred_at
        if stored.tzinfo is None:
            stored = stored.replace(tzinfo=timezone.utc)
        if stored.astimezone(timezone.utc) != body.occurred_at.astimezone(timezone.utc):
            return False
    return True


@router.post("/ledger", status_code=201)
def create_ledger_entry(body: LedgerEntryInput, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    existing = db.scalar(select(BusinessLedgerEntry).where(
        BusinessLedgerEntry.source == "manual",
        BusinessLedgerEntry.external_ref == body.idempotency_key,
    ))
    if existing:
        if not _manual_entry_matches(existing, body):
            raise HTTPException(409, "This idempotency_key was already used for different ledger data.")
        return {**_entry_view(existing), "idempotent": True}
    row = BusinessLedgerEntry(
        owner_id=principal["user_id"], entry_type=body.entry_type, amount_minor=body.amount_minor,
        currency=body.currency.upper(), category=body.category.strip(), description=body.description.strip(),
        source="manual", external_ref=body.idempotency_key, occurred_at=body.occurred_at or utc_now(),
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(BusinessLedgerEntry).where(
            BusinessLedgerEntry.source == "manual",
            BusinessLedgerEntry.external_ref == body.idempotency_key,
        ))
        if existing:
            if not _manual_entry_matches(existing, body):
                raise HTTPException(409, "This idempotency_key was already used for different ledger data.")
            return {**_entry_view(existing), "idempotent": True}
        raise
    db.refresh(row)
    return {**_entry_view(row), "idempotent": False}


@router.get("/summary")
def business_summary(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    entries = db.scalars(select(BusinessLedgerEntry).order_by(BusinessLedgerEntry.occurred_at.asc())).all()
    totals = defaultdict(lambda: {"income_minor": 0, "expense_minor": 0, "refund_minor": 0, "net_minor": 0})
    months = defaultdict(lambda: {"income_minor": 0, "expense_minor": 0, "refund_minor": 0, "net_minor": 0})
    categories = defaultdict(int)
    for row in entries:
        currency = row.currency
        month = row.occurred_at.astimezone(timezone.utc).strftime("%Y-%m")
        target = totals[currency]
        monthly = months[(currency, month)]
        field = {"income": "income_minor", "expense": "expense_minor", "refund": "refund_minor"}.get(row.entry_type)
        if field:
            target[field] += row.amount_minor
            monthly[field] += row.amount_minor
            if row.entry_type == "expense":
                categories[(currency, row.category)] += row.amount_minor
    for target in [*totals.values(), *months.values()]:
        target["net_minor"] = target["income_minor"] - target["expense_minor"] - target["refund_minor"]
    subscriptions = db.scalars(select(Resource).where(Resource.resource_type == "payment_subscription")).all()
    active_subscriptions = [row for row in subscriptions if row.status == "active"]
    trailing_start = utc_now() - timedelta(days=30)
    recurring_30d = defaultdict(int)
    for row in entries:
        occurred = row.occurred_at if row.occurred_at.tzinfo else row.occurred_at.replace(tzinfo=timezone.utc)
        if row.source == "razorpay_subscription" and row.entry_type == "income" and occurred >= trailing_start:
            recurring_30d[row.currency] += row.amount_minor
    return {
        "subscriptions": {"tracked_count": len(subscriptions), "active_count": len(active_subscriptions),
                          "trailing_30d_recurring_income": [{"currency": key, "amount_minor": value}
                                                           for key, value in sorted(recurring_30d.items())]},
        "currencies": [{"currency": key, **value} for key, value in sorted(totals.items())],
        "monthly": [{"currency": key[0], "month": key[1], **value} for key, value in sorted(months.items())],
        "top_expense_categories": [{"currency": key[0], "category": key[1], "amount_minor": amount}
                                   for key, amount in sorted(categories.items(), key=lambda item: item[1], reverse=True)[:8]],
        "ledger_entries": len(entries),
        "disclaimer": "Amounts are integer minor units. This is an internal management ledger, not accounting, tax or statutory financial advice.",
        "generated_at": utc_now().isoformat(),
    }


@router.get("/invoices")
def list_invoices(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    rows = db.scalars(select(Resource).where(Resource.resource_type == "business_invoice").order_by(Resource.updated_at.desc()).limit(200)).all()
    return [{"id": row.id, "invoice_number": row.payload.get("invoice_number"), "title": row.title,
             "status": row.status, **row.payload} for row in rows]


@router.post("/invoices", status_code=201)
def create_invoice(body: InvoiceInput, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    items = [item.model_dump() for item in body.items]
    reject_secret_fields({"items": items, "notes": body.notes})
    amount = sum(item["quantity"] * item["unit_amount_minor"] for item in items)
    if amount <= 0:
        raise HTTPException(422, "Invoice total must be greater than zero.")
    row = Resource(owner_id=principal["user_id"], resource_type="business_invoice", title=f"Invoice for {body.client_name}",
                   status="draft", payload={"client_name": body.client_name, "client_email": body.client_email,
                   "currency": body.currency.upper(), "items": items, "amount_minor": amount,
                   "due_at": body.due_at.isoformat() if body.due_at else None, "notes": body.notes,
                   "created_at": utc_now().isoformat()})
    db.add(row)
    db.flush()
    row.payload = {**row.payload, "invoice_number": f"INV-{utc_now():%Y}-{row.id:06d}"}
    db.commit()
    db.refresh(row)
    return {"id": row.id, "invoice_number": row.payload["invoice_number"], "status": row.status, **row.payload}


@router.post("/invoices/{invoice_id}/transition")
def transition_invoice(invoice_id: int, body: InvoiceTransition, db: Session = Depends(get_db),
                       principal=Depends(require_local_access)):
    row = db.scalar(select(Resource).where(Resource.id == invoice_id, Resource.resource_type == "business_invoice"))
    if not row:
        raise HTTPException(404, "Invoice not found.")
    current = row.status
    allowed = {"draft": {"issued", "void"}, "issued": {"paid", "void"}, "paid": set(), "void": set()}
    if body.status == current:
        return {"id": row.id, "status": row.status, "idempotent": True}
    if body.status not in allowed.get(current, set()):
        raise HTTPException(409, f"Invalid invoice transition: {current} -> {body.status}.")
    if body.status == "paid":
        ref = f"invoice:{row.id}"
        exists = db.scalar(select(BusinessLedgerEntry).where(BusinessLedgerEntry.source == "invoice",
                                                               BusinessLedgerEntry.external_ref == ref))
        if not exists:
            db.add(BusinessLedgerEntry(owner_id=principal["user_id"], entry_type="income",
                amount_minor=int(row.payload["amount_minor"]), currency=row.payload["currency"],
                category="invoice", description=f"Invoice {row.payload['invoice_number']} paid",
                source="invoice", external_ref=ref, occurred_at=utc_now()))
    row.status = body.status
    row.payload = {**row.payload, "status_changed_at": utc_now().isoformat()}
    db.commit()
    return {"id": row.id, "status": row.status, "idempotent": False}


USAGE_METRICS = {"workspaces_total", "tasks_per_month", "creator_drafts_per_month"}


class UsageLimitsInput(BaseModel):
    limits: dict[str, int] = Field(default_factory=dict)

    @field_validator("limits")
    @classmethod
    def validate_limits(cls, value):
        if set(value) - USAGE_METRICS:
            raise ValueError("Only workspaces_total, tasks_per_month and creator_drafts_per_month limits are supported")
        if any(type(limit) is not int or limit < 0 or limit > 1_000_000 for limit in value.values()):
            raise ValueError("Usage limits must be whole numbers between 0 and 1,000,000")
        return value


def _usage_snapshot(db: Session):
    current = utc_now()
    owner_id = db.info.get("principal_id")
    if not owner_id:
        raise RuntimeError("Usage accounting requires an authenticated principal context")
    month_start = current.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    used = {
        "workspaces_total": int(db.scalar(select(func.count(Resource.id)).where(
            Resource.owner_id == owner_id, Resource.resource_type == "workspace", Resource.status != "archived")) or 0),
        "tasks_per_month": int(db.scalar(select(func.count(Resource.id)).where(
            Resource.owner_id == owner_id, Resource.resource_type == "task", Resource.created_at >= month_start)) or 0),
        "creator_drafts_per_month": int(db.scalar(select(func.count(Resource.id)).where(
            Resource.owner_id == owner_id, Resource.resource_type == "content_draft", Resource.created_at >= month_start)) or 0),
    }
    subscriptions = db.scalars(select(Resource).where(
        Resource.owner_id == owner_id, Resource.resource_type == "payment_subscription", Resource.status == "active")
        .order_by(Resource.updated_at.desc())).all()
    subscription = subscriptions[0] if subscriptions else None
    limits = ((subscription.payload or {}).get("usage_limits") or {}) if subscription else {}
    if not isinstance(limits, dict):
        limits = {}
    usage = {}
    for metric, count in used.items():
        limit = limits.get(metric)
        usage[metric] = {"used": count, "limit": limit,
                         "remaining": max(0, int(limit) - count) if limit is not None else None,
                         "exceeded": bool(limit is not None and count >= int(limit))}
    return {"period_start": month_start.isoformat(), "subscription_id": (subscription.payload or {}).get("subscription_id") if subscription else None,
            "usage": usage, "limits": limits}


def enforce_usage_limit(db: Session, metric: str):
    if metric not in USAGE_METRICS:
        raise ValueError("Unknown usage metric")
    snapshot = _usage_snapshot(db)
    item = snapshot["usage"][metric]
    if item["limit"] is not None and item["used"] >= int(item["limit"]):
        raise HTTPException(429, detail={"code": "plan_usage_limit", "metric": metric,
            "used": item["used"], "limit": item["limit"],
            "message": "The active subscription limit has been reached."})


@router.get("/usage")
def business_usage(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    return _usage_snapshot(db)


@router.put("/subscriptions/{subscription_id}/usage-limits")
def update_subscription_usage_limits(subscription_id: str, body: UsageLimitsInput,
                                     db: Session = Depends(get_db), principal=Depends(require_local_access)):
    # Resource owner scoping is applied by the request session; compare provider ID
    # only after tenant filtering so one tenant cannot edit another tenant's limits.
    rows = db.scalars(select(Resource).where(Resource.owner_id == principal["user_id"], Resource.resource_type == "payment_subscription")).all()
    row = next((item for item in rows if item.payload.get("subscription_id") == subscription_id), None)
    if row is None:
        raise HTTPException(404, "Subscription not found.")
    row.payload = {**row.payload, "usage_limits": body.limits}
    db.commit()
    return {"subscription_id": subscription_id, "usage_limits": body.limits}
