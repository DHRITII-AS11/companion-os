"""Separate persistence for anonymous guest-trial identities, sessions and data."""
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base


def utc_now():
    return datetime.now(timezone.utc)


class GuestTrial(Base):
    __tablename__ = "guest_trials"
    __table_args__ = (Index("ix_guest_trials_status_expiry", "status", "expires_at"),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False, default="guest-v1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    retention_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class GuestSession(Base):
    __tablename__ = "guest_sessions"
    __table_args__ = (Index("ix_guest_sessions_guest_expiry", "guest_id", "expires_at"),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guest_trials.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class GuestQuota(Base):
    __tablename__ = "guest_quotas"
    guest_id: Mapped[str] = mapped_column(ForeignKey("guest_trials.id", ondelete="CASCADE"), primary_key=True)
    interactions_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interaction_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class GuestTrialRecord(Base):
    """Allowlisted guest-owned scratch records; never a principal-owned Resource."""
    __tablename__ = "guest_trial_records"
    __table_args__ = (
        CheckConstraint("record_type = 'trial_note'", name="ck_guest_trial_records_type"),
        Index("ix_guest_trial_records_guest_created", "guest_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guest_trials.id", ondelete="CASCADE"), nullable=False)
    record_type: Mapped[str] = mapped_column(String(32), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class GuestTrialConversion(Base):
    """One-time challenge binding an independently authenticated guest and principal."""
    __tablename__ = "guest_trial_conversions"
    __table_args__ = (
        Index("ix_guest_conversion_guest_status", "guest_id", "status"),
        Index("ix_guest_conversion_principal_status", "principal_id", "status"),
        Index("uq_guest_conversion_principal_idempotency", "principal_id", "idempotency_key", unique=True),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guest_trials.id", ondelete="CASCADE"), nullable=False)
    principal_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="CASCADE"), nullable=False)
    challenge_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    imported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    imported_resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
