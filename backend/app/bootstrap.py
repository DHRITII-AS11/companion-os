"""Idempotent creation and adoption of principal-owned starter records."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Resource


def seed_personal_workspace(db: Session, owner_id: str, *, commit: bool = True) -> Resource:
    """Ensure each principal has a private workspace; adopt only legacy local data."""
    row = db.scalar(
        select(Resource)
        .where(Resource.resource_type == "workspace", Resource.owner_id == owner_id)
        .order_by(Resource.id.asc())
    )
    if row is None and owner_id == "local":
        # Before tenant isolation, the starter workspace was created ownerless.
        # It is private data, not a shared catalogue entry, so adopt it for local.
        # Temporarily remove the learner filter for this narrowly scoped legacy
        # adoption query; restore it before any subsequent ORM operation.
        principal_id = db.info.pop("principal_id", None)
        try:
            row = db.scalar(
                select(Resource)
                .where(Resource.resource_type == "workspace", Resource.owner_id.is_(None))
                .order_by(Resource.id.asc())
            )
        finally:
            if principal_id is not None:
                db.info["principal_id"] = principal_id
        if row is not None:
            row.owner_id = owner_id
    if row is None:
        row = Resource(
            owner_id=owner_id,
            resource_type="workspace",
            title="Personal Engineering HQ",
            payload={"template": "engineering", "sections": ["Today", "Learning", "Projects", "Career", "Creator"]},
        )
        db.add(row)
    if commit:
        db.commit()
    return row
