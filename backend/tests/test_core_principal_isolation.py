"""Core ORM records and child rows must remain principal-isolated."""
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Conversation, Message, Memory, Workflow, WorkflowStep, UserIdentity

def test_conversations_memories_workflows_and_children_are_isolated():
    with SessionLocal() as db:
        db.add_all([UserIdentity(id="alpha", handle="alpha", display_name="Alpha"), UserIdentity(id="beta", handle="beta", display_name="Beta")])
        db.commit()
        a = Conversation(owner_id="alpha", title="A")
        b = Conversation(owner_id="beta", title="B")
        wa = Workflow(owner_id="alpha", title="A workflow", objective="test")
        wb = Workflow(owner_id="beta", title="B workflow", objective="test")
        db.add_all([a, b, wa, wb, Memory(owner_id="alpha", category="note", content="alpha"), Memory(owner_id="beta", category="note", content="beta")])
        db.flush()
        db.add_all([Message(conversation_id=a.id, role="user", content="alpha"), Message(conversation_id=b.id, role="user", content="beta"), WorkflowStep(workflow_id=wa.id, sequence=1, agent_key="a", instruction="a"), WorkflowStep(workflow_id=wb.id, sequence=1, agent_key="b", instruction="b")])
        db.commit()
    with SessionLocal() as db:
        db.info["principal_id"] = "alpha"
        assert [x.title for x in db.scalars(select(Conversation)).all()] == ["A"]
        assert [x.content for x in db.scalars(select(Memory)).all()] == ["alpha"]
        assert [x.title for x in db.scalars(select(Workflow)).all()] == ["A workflow"]
        assert [x.content for x in db.scalars(select(Message)).all()] == ["alpha"]
        assert [x.agent_key for x in db.scalars(select(WorkflowStep)).all()] == ["a"]
    with SessionLocal() as db:
        db.info["principal_id"] = "beta"
        assert [x.title for x in db.scalars(select(Conversation)).all()] == ["B"]
        assert [x.content for x in db.scalars(select(Memory)).all()] == ["beta"]