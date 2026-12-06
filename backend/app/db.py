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
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# A Resource with owner_id=None is intentionally shared catalogue/system content.
# Once a request is authenticated, owned rows are visible only to that principal.
@event.listens_for(SessionLocal, "do_orm_execute")
def _scope_owned_resources(execute_state):
    if not (execute_state.is_select or execute_state.is_update or execute_state.is_delete):
        return
    principal_id = execute_state.session.info.get("principal_id")
    if not principal_id:
        return
    from app.models import (Resource, Conversation, Memory, Workflow, Message, WorkflowStep,\n                            ActivityEvent, ActivityConsent, ActivityConsentHistory)
    execute_state.statement = execute_state.statement.options(
        with_loader_criteria(Resource, lambda row: or_(row.owner_id == principal_id, row.owner_id.is_(None)), include_aliases=True),
        with_loader_criteria(Conversation, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(Memory, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(Workflow, lambda row: row.owner_id == principal_id, include_aliases=True),
        with_loader_criteria(Message, lambda row: row.conversation.has(Conversation.owner_id == principal_id), include_aliases=True),
        with_loader_criteria(WorkflowStep, lambda row: row.workflow_id.in_(select(Workflow.id).where(Workflow.owner_id == principal_id)), include_aliases=True),\n        with_loader_criteria(ActivityEvent, lambda row: row.owner_id == principal_id, include_aliases=True),\n        with_loader_criteria(ActivityConsent, lambda row: row.owner_id == principal_id, include_aliases=True),\n        with_loader_criteria(ActivityConsentHistory, lambda row: row.owner_id == principal_id, include_aliases=True),
    )

@event.listens_for(SessionLocal, "before_flush")
def _assign_resource_owner(session, _flush_context, _instances):
    principal_id = session.info.get("principal_id")
    if not principal_id:
        return
    from app.models import (Resource, Conversation, Memory, Workflow, ActivityEvent,\n                            ActivityConsent, ActivityConsentHistory)
    for row in session.new:
        if isinstance(row, (Resource, Conversation, Memory, Workflow, ActivityEvent, ActivityConsent, ActivityConsentHistory)) and row.owner_id is None:
            row.owner_id = principal_id

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
