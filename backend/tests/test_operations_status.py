from pathlib import Path
from types import SimpleNamespace
import os
import time

from app import security_ops


class FakeDB:
    def __init__(self):
        self.values = iter([3, 7])

    def scalar(self, _statement):
        return next(self.values)


def test_operations_status_reports_missing_backup_configuration(monkeypatch):
    monkeypatch.setattr(security_ops, "_require_master_credential", lambda _auth: None)
    monkeypatch.setattr(security_ops, "readiness_status", lambda: {"status": "ready"})
    monkeypatch.delenv("COMPANION_BACKUP_DIR", raising=False)
    result = security_ops.operations_status("Bearer " + "x" * 40, FakeDB())
    assert result["readiness"] == "ready"
    assert result["active_principals"] == 3
    assert result["security_audit_events_24h"] == 7
    assert result["backup"]["status"] == "not_configured"
    assert "backup_not_configured" in result["alerts"]
    assert "credentials" not in str(result).lower()


def test_operations_status_reports_backup_age_and_staleness(monkeypatch, tmp_path):
    monkeypatch.setattr(security_ops, "_require_master_credential", lambda _auth: None)
    monkeypatch.setattr(security_ops, "readiness_status", lambda: {"status": "ready"})
    monkeypatch.setenv("COMPANION_BACKUP_DIR", str(tmp_path))
    backup = tmp_path / "companion-os-test.dump"
    backup.write_bytes(b"backup")
    checksum = Path(str(backup) + ".sha256")
    checksum.write_text("digest  companion-os-test.dump\n", encoding="utf-8")
    old = time.time() - 200_000
    os.utime(backup, (old, old))
    os.utime(checksum, (old, old))
    result = security_ops.operations_status("Bearer " + "x" * 40, FakeDB())
    assert result["backup"]["status"] == "stale"
    assert result["backup"]["checksum_present"] is True
    assert result["backup"]["latest_age_seconds"] >= 200_000
    assert "backup_stale" in result["alerts"]


def test_operations_status_rejects_symlinked_backup_directory(monkeypatch, tmp_path):
    monkeypatch.setattr(security_ops, "_require_master_credential", lambda _auth: None)
    monkeypatch.setattr(security_ops, "readiness_status", lambda: {"status": "ready"})
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "linked"
    link.symlink_to(real, target_is_directory=True)
    monkeypatch.setenv("COMPANION_BACKUP_DIR", str(link))
    result = security_ops.operations_status("Bearer " + "x" * 40, FakeDB())
    assert result["backup"]["status"] == "missing"
