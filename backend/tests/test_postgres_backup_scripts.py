"""Safety tests for the destructive PostgreSQL restore wrapper."""
import hashlib
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
RESTORE_SCRIPT = ROOT / "scripts" / "restore-postgres.sh"


def _restore_environment(tmp_path: Path, backup: Path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "pg_restore.calls"
    fake = bin_dir / "pg_restore"
    fake.write_text(
        "#!/usr/bin/env bash\n"
        "printf '%s\\n' \"$*\" >> \"$PG_RESTORE_CALLS\"\n"
        "exit 0\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
        "PG_RESTORE_CALLS": str(calls),
        "CONFIRM_RESTORE": "restore_test",
        "BACKUP_FILE": str(backup),
        "PGHOST": "localhost",
        "PGPORT": "5432",
        "PGUSER": "companion",
        "PGDATABASE": "restore_test",
    }
    return env, calls


def test_restore_rejects_missing_checksum_before_running_pg_restore(tmp_path):
    backup = tmp_path / "backup.dump"
    backup.write_bytes(b"custom-format-dump")
    env, calls = _restore_environment(tmp_path, backup)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "checksum sidecar is required" in result.stderr
    assert not calls.exists()


def test_restore_rejects_corrupt_checksum_before_running_pg_restore(tmp_path):
    backup = tmp_path / "backup.dump"
    backup.write_bytes(b"custom-format-dump")
    (tmp_path / "backup.dump.sha256").write_text("0" * 64 + "  backup.dump\n", encoding="utf-8")
    env, calls = _restore_environment(tmp_path, backup)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert not calls.exists()


def test_restore_checks_dump_and_checksum_before_invoking_pg_restore(tmp_path):
    backup = tmp_path / "backup.dump"
    backup.write_bytes(b"custom-format-dump")
    digest = hashlib.sha256(backup.read_bytes()).hexdigest()
    (tmp_path / "backup.dump.sha256").write_text(f"{digest}  backup.dump\n", encoding="utf-8")
    env, calls = _restore_environment(tmp_path, backup)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    invocations = calls.read_text(encoding="utf-8").splitlines()
    assert len(invocations) == 2
    assert "--list" in invocations[0]
    assert "--clean" in invocations[1] and "--exit-on-error" in invocations[1]
    assert "--single-transaction" in invocations[1]
