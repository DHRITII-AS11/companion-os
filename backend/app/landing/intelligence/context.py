"""Actor-authorized, provenance-preserving landing retrieval."""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from typing import Any
import json
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Resource
from app.knowledge_library import _rank

MAX_DOCUMENTS = 50
MAX_CHUNKS = 8
MAX_CANDIDATE_CHUNKS = 1_000
MAX_CONTEXT_CHARS = 12_000
MAX_CHUNK_CHARS = 12_000


def _safe_page(value: Any) -> int:
    try:
        page = int(value)
    except (TypeError, ValueError, OverflowError):
        return 1
    return max(1, min(page, 1_000_000))


def retrieve_knowledge_context(db: Session, *, actor_id: str, query: str,
                               limit: int = MAX_CHUNKS) -> list[dict[str, Any]]:
    """Load only principal-owned documents before ranking or exposing their text."""
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise HTTPException(401, "Authenticated principal required")
    if not isinstance(query, str) or not query.strip():
        return []
    rows = db.scalars(
        select(Resource)
        .where(Resource.resource_type == "knowledge_document", Resource.owner_id == actor_id)
        .order_by(Resource.updated_at.desc())
        .limit(MAX_DOCUMENTS)
    ).all()
    corpus: list[dict[str, Any]] = []
    for row in rows:
        payload = row.payload if isinstance(row.payload, dict) else {}
        chunks = payload.get("chunks", [])
        if not isinstance(chunks, list):
            continue
        for chunk in chunks:
            if len(corpus) >= MAX_CANDIDATE_CHUNKS:
                break
            if not isinstance(chunk, dict) or not isinstance(chunk.get("text"), str):
                continue
            text = chunk["text"][:MAX_CHUNK_CHARS]
            if not text.strip():
                continue
            corpus.append({
                **chunk,
                "text": text,
                "document_id": row.id,
                "document_title": row.title,
                "document_owner": row.owner_id,
                "document_updated_at": row.updated_at,
                "document_created_at": row.created_at,
            })
        if len(corpus) >= MAX_CANDIDATE_CHUNKS:
            break

    ranked = _rank(query[:2000], corpus, limit=max(1, min(limit, MAX_CHUNKS)))
    results: list[dict[str, Any]] = []
    total = 0
    for item in ranked:
        # Defense in depth: never rely on ranking or model to filter an unauthorized row.
        if not isinstance(item, dict) or item.get("document_owner") != actor_id:
            continue
        excerpt = item.get("text")
        if not isinstance(excerpt, str):
            continue
        excerpt = excerpt[:MAX_CHUNK_CHARS]
        updated = item.get("document_updated_at")
        created = item.get("document_created_at")
        score_value = item.get("score", 0.0)
        try:
            score = float(score_value)
        except (TypeError, ValueError, OverflowError):
            score = 0.0
        if not isfinite(score):
            score = 0.0
        title = str(item.get("document_title") or "Knowledge document")[:180]
        source_ref = "kl_" + uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"companion-os:knowledge:{item['document_id']}:{item.get('id', 'unknown')}",
        ).hex
        record = {
            "context_id": str(uuid.uuid4()),
            "source_kind": "knowledge_library",
            "source_ref": source_ref,
            "title": title,
            "excerpt": excerpt,
            "locator": {"page": _safe_page(item.get("page", 1)),
                        "chunk": str(item.get("id", ""))[:80]},
            "score": score,
            "retrieval_mode": str(item.get("retrieval_mode", "bm25-lexical"))[:40],
            "created_at": (created or datetime.now(timezone.utc)).isoformat(),
            "updated_at": (updated or datetime.now(timezone.utc)).isoformat(),
            "access_checked": True,
        }
        record_size = len(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
        if total + record_size > MAX_CONTEXT_CHARS:
            break
        total += record_size
        results.append(record)
    return results
