"""Actor-authorized, provenance-preserving landing retrieval."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Resource
from app.knowledge_library import _rank

MAX_DOCUMENTS = 50
MAX_CHUNKS = 8
MAX_CONTEXT_CHARS = 12_000


def retrieve_knowledge_context(db: Session, *, actor_id: str, query: str,
                               limit: int = MAX_CHUNKS) -> list[dict[str, Any]]:
    """Load only principal-owned documents before ranking or exposing their text."""
    if not actor_id:
        raise HTTPException(401, "Authenticated principal required")
    rows = db.scalars(
        select(Resource)
        .where(Resource.resource_type == "knowledge_document", Resource.owner_id == actor_id)
        .order_by(Resource.updated_at.desc())
        .limit(MAX_DOCUMENTS)
    ).all()
    corpus: list[dict[str, Any]] = []
    for row in rows:
        for chunk in row.payload.get("chunks", []):
            if not isinstance(chunk, dict) or not isinstance(chunk.get("text"), str):
                continue
            corpus.append({
                **chunk,
                "document_id": row.id,
                "document_title": row.title,
                "document_owner": row.owner_id,
                "document_updated_at": row.updated_at,
                "document_created_at": row.created_at,
            })
    ranked = _rank(query[:2000], corpus, limit=max(1, min(limit, MAX_CHUNKS)))
    results: list[dict[str, Any]] = []
    total = 0
    for item in ranked:
        # Defense in depth: never rely on ranking or model to filter an unauthorized row.
        if item.get("document_owner") != actor_id:
            continue
        excerpt = str(item.get("text", ""))[:2400]
        if total + len(excerpt) > MAX_CONTEXT_CHARS:
            break
        total += len(excerpt)
        updated = item.get("document_updated_at")
        created = item.get("document_created_at")
        results.append({
            "context_id": str(uuid.uuid4()),
            "source_kind": "knowledge_library",
            "source_ref": "kl_" + uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"companion-os:knowledge:{item['document_id']}:{item.get('id', 'unknown')}",
            ).hex,
            "title": str(item.get("document_title", "Knowledge document"))[:180],
            "excerpt": excerpt,
            "locator": {"page": int(item.get("page", 1)), "chunk": str(item.get("id", ""))[:80]},
            "score": float(item.get("score", 0.0)),
            "retrieval_mode": str(item.get("retrieval_mode", "bm25-lexical")),
            "created_at": (created or datetime.now(timezone.utc)).isoformat(),
            "updated_at": (updated or datetime.now(timezone.utc)).isoformat(),
            "access_checked": True,
        })
    return results
