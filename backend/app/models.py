"""Persistent resources, conversations, memories and workflow execution records."""
from datetime import datetime, timezone
from sqlalchemy import BigInteger, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base, SHARED_RESOURCE_TYPES

def utc_now(): return datetime.now(timezone.utc)

class Resource(Base):
    __tablename__ = "resources"
    __table_args__ = (
        Index("ix_resource_type_updated", "resource_type", "updated_at"),
        Index("ix_resources_owner_type", "owner_id", "resource_type"),
        CheckConstraint(
            "owner_id IS NOT NULL OR resource_type IN (" + ", ".join(f"'{kind}'" for kind in SHARED_RESOURCE_TYPES) + ")",
            name="ck_resources_null_owner_shared_type",
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_resources_owner_identity"), nullable=True, index=True)
    resource_type: Mapped[str] = mapped_column(String(48), index=True)
    title: Mapped[str] = mapped_column(String(240))
    status: Mapped[str] = mapped_column(String(32), default="active")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_conversations_owner_identity"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(240), default="New conversation")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    role: Mapped[str] = mapped_column(String(24))
    content: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    conversation: Mapped[Conversation] = relationship(back_populates="messages")

class Memory(Base):
    __tablename__ = "memories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_memories_owner_identity"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(48), index=True)
    content: Mapped[str] = mapped_column(Text)
    importance: Mapped[int] = mapped_column(Integer, default=3)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    source_type: Mapped[str] = mapped_column(String(32), default="user_explicit", server_default="user_explicit")
    source_ref: Mapped[str | None] = mapped_column(String(240), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, server_default="1.0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

class Workflow(Base):
    __tablename__ = "workflows"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_workflows_owner_identity"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(240))
    objective: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="queued")
    plan: Mapped[list] = mapped_column(JSON, default=list)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

class WorkflowStep(Base):
    __tablename__ = "workflow_steps"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workflow_id: Mapped[int] = mapped_column(ForeignKey("workflows.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    agent_key: Mapped[str] = mapped_column(String(64))
    instruction: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    output: Mapped[dict] = mapped_column(JSON, default=dict)


class PaymentWebhookEvent(Base):
    """Provider event inbox with a database-enforced idempotency key."""
    __tablename__ = "payment_webhook_events"
    event_id: Mapped[str] = mapped_column(String(160), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(80), default="unknown")
    order_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    payment_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class PaymentRefundRequest(Base):
    """Durable refund reservation; outstanding requests reserve captured balance."""
    __tablename__ = "payment_refund_requests"
    __table_args__ = (
        UniqueConstraint("owner_id", "idempotency_key", name="uq_payment_refund_owner_idempotency"),
        UniqueConstraint("provider_refund_id", name="uq_payment_refund_provider_id"),
        CheckConstraint("amount_minor > 0", name="ck_payment_refund_amount_positive"),
        Index("ix_payment_refund_owner_payment_status", "owner_id", "payment_resource_id", "status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_payment_refund_owner_identity"), nullable=False, index=True)
    payment_resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id", ondelete="RESTRICT", name="fk_payment_refund_resource"), nullable=False, index=True)
    payment_id: Mapped[str] = mapped_column(String(128), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="requested", server_default="requested", nullable=False)
    provider_refund_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    provider_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, server_default=func.now(), nullable=False)


class UserIdentity(Base):
    """Stable internal principal registry; authentication and ownership are layered on separately."""
    __tablename__ = "user_identities"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    handle: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class ActivityConsent(Base):
    """Per-principal privacy preference controlling behavioural evidence collection."""
    __tablename__ = "daily_activity_consent"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_daily_activity_consent_owner_identity"), unique=True, default="local", nullable=False)
    analytics_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    retention_days: Mapped[int] = mapped_column(Integer, default=365, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), default="1", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class ActivityConsentHistory(Base):
    """Minimal audit trail of consent transitions; contains no activity content."""
    __tablename__ = "daily_activity_consent_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_daily_activity_consent_history_owner_identity"), default="local", nullable=False, index=True)
    analytics_enabled: Mapped[bool] = mapped_column(nullable=False)
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class ActivityEvent(Base):
    """Normalized, queryable learning activity and assessment evidence."""
    __tablename__ = "daily_activity_events"
    __table_args__ = (
        Index("ix_daily_activity_owner_occurred", "owner_id", "occurred_at"),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_daily_activity_owner_idempotency_key"),
        Index("ix_daily_activity_occurred", "occurred_at"),
        Index("ix_daily_activity_source_type", "source", "activity_type"),
        Index("ix_daily_activity_outcome", "outcome"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT", name="fk_daily_activity_owner_identity"), default="local", nullable=False)
    source: Mapped[str] = mapped_column(String(48), nullable=False)
    activity_type: Mapped[str] = mapped_column(String(48), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    skill_tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(24), default="unknown", nullable=False)
    evidence_ref: Mapped[str | None] = mapped_column(String(160), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(160), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class BusinessLedgerEntry(Base):
    """Owner-scoped, integer-minor-unit financial ledger; never stores payment credentials."""
    __tablename__ = "business_ledger_entries"
    __table_args__ = (
        Index("ix_business_ledger_owner_occurred", "owner_id", "occurred_at"),
        UniqueConstraint("owner_id", "source", "external_ref", name="uq_business_ledger_external_ref"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT"), nullable=False, index=True)
    entry_type: Mapped[str] = mapped_column(String(16), nullable=False)
    amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    description: Mapped[str] = mapped_column(String(240), nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    external_ref: Mapped[str | None] = mapped_column(String(160), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class Notification(Base):
    """Persistent in-app notification with tenant-scoped idempotency and delivery state."""
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("owner_id", "event_key", name="uq_notification_owner_event"),
        Index("ix_notifications_owner_status_due", "owner_id", "status", "scheduled_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_identities.id", ondelete="RESTRICT"), nullable=False, index=True)
    event_key: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="reminder", nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="scheduled", nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(String(240), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class SecurityAuditEvent(Base):
    """Minimal security audit metadata; request bodies and credentials are never captured."""
    __tablename__ = "security_audit_events"
    __table_args__ = (Index("ix_security_audit_owner_created", "owner_id", "created_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("user_identities.id", ondelete="SET NULL"), nullable=True, index=True)
    request_id: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    route: Mapped[str] = mapped_column(String(180), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    client_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class RateLimitBucket(Base):
    """Database-backed fixed-window counter shared across application workers."""
    __tablename__ = "rate_limit_buckets"
    bucket_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    request_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    window_started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
