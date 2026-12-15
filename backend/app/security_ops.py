"""Security audit visibility and production readiness diagnostics."""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.db import get_db, engine
from app.models import SecurityAuditEvent, UserIdentity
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



def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@router.get("/operations")
def operations_status(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Master-only operational snapshot; never returns credentials or raw exception text."""
    from app.config import settings

    _require_master_credential(authorization)
    now = datetime.now(timezone.utc)
    readiness = readiness_status()
    readiness_code = getattr(readiness, "status_code", 200)
    active_principals = None
    audit_events_24h = None
    database_status = "ok" if readiness_code == 200 else "unavailable_or_migration_drift"
    if readiness_code == 200:
        try:
            active_principals = db.scalar(
                select(func.count()).select_from(UserIdentity).where(UserIdentity.is_active.is_(True))
            ) or 0
            audit_events_24h = db.scalar(
                select(func.count()).select_from(SecurityAuditEvent).where(
                    SecurityAuditEvent.created_at >= now - timedelta(hours=24)
                )
            ) or 0
        except Exception:
            db.rollback()
            database_status = "unavailable"

    backup_dir_value = os.getenv("COMPANION_BACKUP_DIR", "").strip()
    backup = {
        "configured": bool(backup_dir_value),
        "latest_age_seconds": None,
        "checksum_present": False,
        "integrity": "not_checked",
        "status": "not_configured" if not backup_dir_value else "missing",
    }
    if backup_dir_value:
        backup_dir = Path(backup_dir_value).expanduser()
        try:
            if backup_dir.is_dir() and not backup_dir.is_symlink():
                candidates = []
                for candidate in backup_dir.glob("companion-os-*.dump"):
                    if candidate.is_file() and not candidate.is_symlink():
                        checksum = Path(str(candidate) + ".sha256")
                        if checksum.is_file() and not checksum.is_symlink():
                            candidates.append((candidate.stat().st_mtime, candidate, checksum))
                if candidates:
                    modified, latest, checksum = max(candidates, key=lambda item: item[0])
                    backup["latest_age_seconds"] = max(0, int(now.timestamp() - modified))
                    backup["checksum_present"] = True
                    expected = checksum.read_text(encoding="utf-8").split()[0]
                    actual = _sha256_file(latest)
                    if len(expected) != 64 or not hmac.compare_digest(expected.lower(), actual):
                        backup["integrity"] = "invalid"
                        backup["status"] = "checksum_invalid"
                    else:
                        backup["integrity"] = "verified"
                        backup["status"] = "fresh" if backup["latest_age_seconds"] <= settings.backup_max_age_seconds else "stale"
        except (OSError, ValueError, IndexError):
            backup["status"] = "unavailable"

    alerts = []
    if database_status != "ok":
        alerts.append("database_not_ready")
    if backup["status"] == "not_configured":
        alerts.append("backup_not_configured")
    elif backup["status"] == "missing":
        alerts.append("backup_missing")
    elif backup["status"] == "stale":
        alerts.append("backup_stale")
    elif backup["status"] == "checksum_invalid":
        alerts.append("backup_checksum_invalid")
    elif backup["status"] == "unavailable":
        alerts.append("backup_status_unavailable")

    return {
        "timestamp": now.isoformat(),
        "readiness": "ready" if database_status == "ok" else "not_ready",
        "database": database_status,
        "active_principals": int(active_principals) if active_principals is not None else None,
        "security_audit_events_24h": int(audit_events_24h) if audit_events_24h is not None else None,
        "scheduler": {
            "enabled": bool(settings.scheduler_enabled),
            "interval_seconds": max(15, int(settings.scheduler_interval_seconds)),
            "execution_model": "single-process-in-process",
        },
        "backup": backup,
        "alerts": alerts,
    }
