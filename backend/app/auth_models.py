"""Credential and short-lived challenge records for Companion OS authentication."""
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String, Integer, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base

class UserCredential(Base):
    __tablename__ = "user_credentials"
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("user_identities.id", ondelete="CASCADE"), primary_key=True)
    email: Mapped[str | None] = mapped_column(String(254), unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    companion_id: Mapped[str | None] = mapped_column(String(24), unique=True, nullable=True, index=True)
    phone_ciphertext: Mapped[str | None] = mapped_column(String(512), nullable=True)
    phone_lookup: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)
    phone_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class AuthOTPChallenge(Base):
    __tablename__ = "auth_otp_challenges"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("user_identities.id", ondelete="CASCADE"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(24), nullable=False)
    otp_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    reset_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reset_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (Index("ix_auth_otp_user_purpose_created", "user_id", "purpose", "created_at"),)
