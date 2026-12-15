"""Separate persistence for anonymous guest-trial identities and sessions."""
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String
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
