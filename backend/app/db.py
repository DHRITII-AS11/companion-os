"""SQLAlchemy engine, request-scoped sessions and principal-aware resource isolation."""
from sqlalchemy import create_engine, event, or_, select
from sqlalchemy.orm import DeclarativeBase, sessionmaker, with_loader_criteria
from app.config import settings

class Base(DeclarativeBase):
    pass

opts = {"pool_pre_ping": True}
if settings.database_url.startswith("sqlite"):
    opts["connect_args"] = {"check_same_thread": False}
engine = create_engine(settings.database_url, **opts)
if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        # SQLite parses FK declarations but does not enforce them by default.
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

from sqlalchemy.orm import Session as SQLAlchemySession

class PrincipalScopedSession(SQLAlchemySession):
    """Prevent identity-map hits from bypassing tenant criteria after context changes.

    Request sessions should have one principal. This defensive refresh also makes
    internal sessions safe if a maintenance workflow deliberately changes context.
    """
    def connection(self, *args, **kwargs):
        """Deny public Core connection access in a tenant-bound session.

        SQLAlchemy's ORM execution and unit-of-work use its private
        _connection_for_bind() path; application code must use mapped ORM
        statements so tenant criteria remain attached to every operation.
        """
        if self.info.get("principal_id"):
            raise PermissionError(
                "Direct Connection access is disabled in principal-scoped sessions; use ORM-mapped statements."
            )
        return super().connection(*args, **kwargs)

    def get_bind(self, *args, **kwargs):
        if self.info.get("principal_id"):
            # ORM internals resolve their bind through this exact private path.
            # Deny application-level extraction of the Engine, which would let
            # callers open unscoped Core or DBAPI connections.
            import sys
            caller = sys._getframe(1)
            caller_module = caller.f_globals.get("__name__", "")
            internal_flush_connection = (
                caller_module == "sqlalchemy.orm.session"
                and caller.f_code.co_name == "connection"
                and getattr(caller.f_locals.get("self"), "session", None) is self
            )
            if not (
                (caller_module.startswith("sqlalchemy.orm.") and caller.f_code.co_name.startswith("_"))
                or internal_flush_connection
            ):
                raise PermissionError(
                    "Direct Engine access is disabled in principal-scoped sessions; use tenant-scoped ORM statements."
                )
        return super().get_bind(*args, **kwargs)

    def get(self, entity, ident, **kwargs):
        principal_id = self.info.get("principal_id")
        if principal_id:
            from app.models import (
                Resource, Conversation, Memory, Workflow, Message, WorkflowStep,
                ActivityEvent, ActivityConsent, ActivityConsentHistory,
                BusinessLedgerEntry, Notification, SecurityAuditEvent, PaymentRefundRequest,
            )
            scoped_entities = {
                Resource, Conversation, Memory, Workflow, Message, WorkflowStep,
                ActivityEvent, ActivityConsent, ActivityConsentHistory,
                BusinessLedgerEntry, Notification, SecurityAuditEvent, PaymentRefundRequest,
            }
            if entity in scoped_entities:
                # Force a SELECT so do_orm_execute's principal criteria are applied;
                # a cached object must never be returned across principal contexts.
                kwargs["populate_existing"] = True
        return super().get(entity, ident, **kwargs)


SessionLocal = sessionmaker(bind=engine, class_=PrincipalScopedSession, autoflush=False, autocommit=False)

# Only explicitly classified catalogue/feed resources may be shared. Unknown null-owner
# resource types fail closed for authenticated principals.
SHARED_RESOURCE_TYPES = ("course", "lesson", "feed_item", "challenge", "intel_item", "integration", "knowledge_document")
@event.listens_for(SessionLocal, "do_orm_execute")
def _scope_owned_resources(execute_state):
    principal_id = execute_state.session.info.get("principal_id")
    if principal_id and not execute_state.is_orm_statement:
        # Session.execute(text(...)) and Core Table statements bypass ORM loader
        # criteria. They are forbidden in a tenant context; use mapped ORM
        # entities so ownership predicates are injected and tested centrally.
        raise PermissionError(
            "Textual SQL and SQLAlchemy Core statements are disabled in principal-scoped sessions; use ORM-mapped statements."
        )
    if not (execute_state.is_select or execute_state.is_update or execute_state.is_delete):
        return
    if not principal_id:
        return
    if execute_state.is_update:
        # Tenant filters constrain which rows may be updated, but do not by
        # themselves constrain SET values. Prevent bulk reassignment of owner
        # IDs and child foreign keys that could transfer a row across tenants.
        values = getattr(execute_state.statement, "_values", None) or {}
        changed_columns = {getattr(key, "key", key) for key in values}
        table = getattr(execute_state.statement, "table", None)
        table_name = getattr(table, "name", None)
        immutable_tenant_columns = {"owner_id"}
        if table_name == "messages":
            immutable_tenant_columns.add("conversation_id")
        elif table_name == "workflow_steps":
            immutable_tenant_columns.add("workflow_id")
        elif table_name == "payment_refund_requests":
            immutable_tenant_columns.add("payment_resource_id")
        if changed_columns.intersection(immutable_tenant_columns):
            raise PermissionError(
                "Tenant ownership and parent references cannot be changed by bulk updates"
            )
    from app.models import (Resource, Conversation, Memory, Workflow, Message, WorkflowStep,
                            ActivityEvent, ActivityConsent, ActivityConsentHistory,
                            BusinessLedgerEntry, Notification, SecurityAuditEvent, PaymentRefundRequest)
    resource_criteria = (
        (lambda row: row.owner_id == principal_id)
        if (execute_state.is_update or execute_state.is_delete)
        else (lambda row: or_(row.owner_id == principal_id, (row.owner_id.is_(None) & row.resource_type.in_(SHARED_RESOURCE_TYPES))))
    )
    execute_state.statement = execute_state.statement.options(
        with_loader_criteria(Resource, resource_criteria, include_aliases=True),
        with_loader_criteria(Conversation, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(Memory, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(Workflow, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(Message, lambda row: row.conversation.has(Conversation.owner_id == principal_id), include_aliases=True),
        with_loader_criteria(WorkflowStep, lambda row: row.workflow_id.in_(select(Workflow.id).where(Workflow.owner_id == principal_id)), include_aliases=True),
        with_loader_criteria(ActivityEvent, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(ActivityConsent, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(ActivityConsentHistory, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(BusinessLedgerEntry, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(Notification, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(SecurityAuditEvent, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(PaymentRefundRequest, lambda row: row.owner_id == principal_id, include_aliases=True),
    )

@event.listens_for(SessionLocal, "before_flush")
def _assign_resource_owner(session, _flush_context, _instances):
    principal_id = session.info.get("principal_id")
    if not principal_id:
        return
    from app.models import (Resource, Conversation, Message, Memory, Workflow, WorkflowStep,
                            ActivityEvent, ActivityConsent, ActivityConsentHistory,
                            BusinessLedgerEntry, Notification, PaymentRefundRequest)
    for row in session.new:
        if isinstance(row, Resource) and session.info.get("allow_shared_resource_seed") and row.resource_type in SHARED_RESOURCE_TYPES:
            continue
        if isinstance(row, (Resource, Conversation, Memory, Workflow, ActivityEvent, ActivityConsent, ActivityConsentHistory,
                                                   BusinessLedgerEntry, Notification, PaymentRefundRequest)):
            if row.owner_id is None:
                row.owner_id = principal_id
            elif row.owner_id != principal_id:
                raise PermissionError("Rows can only be created for the active principal")
    # Child rows without their own owner column must be attached only to a
    # parent owned by the active principal. This protects future routes too.
    for row in session.new:
        if isinstance(row, Message):
            parent = row.conversation or session.get(Conversation, row.conversation_id)
            if parent is None or parent.owner_id != principal_id:
                raise PermissionError("Messages can only be created inside the active principal's conversations")
        elif isinstance(row, WorkflowStep):
            parent = next((item for item in session.new if isinstance(item, Workflow) and item.id == row.workflow_id), None)
            if parent is None and row.workflow_id is not None:
                parent = session.get(Workflow, row.workflow_id)
            if parent is None or parent.owner_id != principal_id:
                raise PermissionError("Workflow steps can only be created inside the active principal's workflows")
        elif isinstance(row, PaymentRefundRequest):
            payment = session.get(Resource, row.payment_resource_id)
            if payment is None or payment.owner_id != principal_id:
                raise PermissionError("Refunds can only reference payments owned by the active principal")
    # Existing owned rows must never be reassigned to another principal, and
    # refund foreign keys must remain attached to a payment owned by this tenant.
    for row in session.dirty:
        if isinstance(row, (Resource, Conversation, Memory, Workflow, ActivityEvent, ActivityConsent, ActivityConsentHistory,
                            BusinessLedgerEntry, Notification, PaymentRefundRequest)):
            if row.owner_id != principal_id:
                raise PermissionError("Rows cannot be reassigned outside the active principal")
        if isinstance(row, PaymentRefundRequest):
            payment = session.get(Resource, row.payment_resource_id)
            if payment is None or payment.owner_id != principal_id:
                raise PermissionError("Refunds can only reference payments owned by the active principal")
    # Shared catalogue rows are readable but immutable from ordinary principal sessions.
    for row in (*session.dirty, *session.deleted):
        if isinstance(row, Resource) and row.owner_id is None and row.resource_type in SHARED_RESOURCE_TYPES:
            if session.info.get("allow_shared_resource_seed"):
                continue
            if row in session.deleted or session.is_modified(row, include_collections=True):
                raise PermissionError("Shared catalogue resources are read-only")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
