"""Security audit visibility and production readiness diagnostics."""
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db, engine
from app.models import SecurityAuditEvent
from app.auth_routes import _require_master_credential
from app.security import require_local_access

router = APIRouter(prefix="/api/v1/security", tags=["Security, Reliability & Quality"])


@router.get("/audit")
def audit_events(limit: int = Query(default=100, ge=1, le=250),
                 db: Session = Depends(get_db), principal=Depends(require_local_access)):
    rows = db.scalars(select(SecurityAuditEvent).order_by(SecurityAuditEvent.created_at.desc()).limit(limit)).all()
    return [{"id": row.id, "request_id": row.request_id, "method": row.method, "route": row.route,
             "status_code": row.status_code, "client_fingerprint": row.client_fingerprint[:12],
             "created_at": row.created_at.isoformat()} for row in rows]


@router.get("/admin-audit")
def admin_audit_events(limit: int = Query(default=100, ge=1, le=250),
                       authorization: str | None = Header(default=None),
                       db: Session = Depends(get_db)):
    """Expose cross-principal security metadata only to the master operator."""
    _require_master_credential(authorization)
    rows = db.scalars(select(SecurityAuditEvent).order_by(SecurityAuditEvent.created_at.desc()).limit(limit)).all()
    return [{"id": row.id, "owner_id": row.owner_id, "request_id": row.request_id,
             "method": row.method, "route": row.route, "status_code": row.status_code,
             "client_fingerprint": row.client_fingerprint[:12],
             "created_at": row.created_at.isoformat()} for row in rows]


def readiness_status():
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
            revision = connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one_or_none()
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
        expected = ScriptDirectory.from_config(config).get_current_head()
        if revision != expected:
            return JSONResponse({"status": "not_ready", "database": "ok", "migration_revision": revision,
                                 "expected_migration_revision": expected}, status_code=503)
        return {"status": "ready", "database": "ok", "migration_revision": revision,
                "timestamp": datetime.now(timezone.utc).isoformat()}
    except Exception:
        return JSONResponse({"status": "not_ready", "database": "unavailable", "migration_revision": None}, status_code=503)


@router.get("/readiness")
def readiness(_: dict = Depends(require_local_access)):
    return readiness_status()
