"""Safety tests for the destructive PostgreSQL restore wrapper."""
import hashlib
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
RESTORE_SCRIPT = ROOT / "scripts" / "restore-postgres.sh"


def _restore_environment(tmp_path: Path, backup: Path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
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


def _write_valid_backup(backup: Path):
    backup.write_bytes(b"custom-format-dump")
    digest = hashlib.sha256(backup.read_bytes()).hexdigest()
    Path(f"{backup}.sha256").write_text(
        f"{digest}  {backup.name}\\n", encoding="utf-8"
    )


def test_restore_rejects_missing_checksum_before_running_pg_restore(tmp_path):
    backup = tmp_path / "backup.dump"
    backup.write_bytes(b"custom-format-dump")
    env, calls = _restore_environment(tmp_path, backup)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "Checksum sidecar" in result.stderr
    assert not calls.exists()


def test_restore_rejects_corrupt_checksum_before_running_pg_restore(tmp_path):
    backup = tmp_path / "backup.dump"
    backup.write_bytes(b"custom-format-dump")
    Path(f"{backup}.sha256").write_text("0" * 64 + f"  {backup.name}\\n", encoding="utf-8")
    env, calls = _restore_environment(tmp_path, backup)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert not calls.exists()


def test_restore_rejects_symlinked_backup_and_checksum(tmp_path):
    real_backup = tmp_path / "real.dump"
    _write_valid_backup(real_backup)
    backup_link = tmp_path / "linked.dump"
    backup_link.symlink_to(real_backup)
    env, calls = _restore_environment(tmp_path, backup_link)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "not a symlink" in result.stderr
    assert not calls.exists()

    checksum_link_backup = tmp_path / "checksum-link.dump"
    checksum_link_backup.write_bytes(real_backup.read_bytes())
    Path(f"{checksum_link_backup}.sha256").symlink_to(Path(f"{real_backup}.sha256"))
    env, calls = _restore_environment(tmp_path, checksum_link_backup)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "not a symlink" in result.stderr
    assert not calls.exists()


def test_restore_refuses_maintenance_database_before_running_pg_restore(tmp_path):
    backup = tmp_path / "backup.dump"
    _write_valid_backup(backup)
    env, calls = _restore_environment(tmp_path, backup)
    env["PGDATABASE"] = "postgres"
    env["CONFIRM_RESTORE"] = "postgres"
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "maintenance database" in result.stderr
    assert not calls.exists()


def test_restore_checks_dump_and_checksum_before_invoking_pg_restore(tmp_path):
    backup = tmp_path / "backup.dump"
    _write_valid_backup(backup)
    env, calls = _restore_environment(tmp_path, backup)
    result = subprocess.run(["bash", str(RESTORE_SCRIPT)], env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    invocations = calls.read_text(encoding="utf-8").splitlines()
    assert len(invocations) == 2
    assert "--list" in invocations[0]
    assert "--clean" in invocations[1] and "--exit-on-error" in invocations[1]
    assert "--single-transaction" in invocations[1]
