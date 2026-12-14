#!/usr/bin/env bash
# Destructive integration test: uses uniquely named disposable databases only.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

: "${PGHOST:?Set PGHOST}"
: "${PGPORT:=5432}"
: "${PGUSER:?Set PGUSER}"
: "${PGADMIN_DATABASE:=postgres}"
command -v createdb >/dev/null
command -v dropdb >/dev/null
command -v psql >/dev/null

suffix="${GITHUB_RUN_ID:-local}_$$"
source_db="companion_backup_src_${suffix}"
restore_db="companion_backup_restore_${suffix}"
tmp_dir="$(mktemp -d)"
cleanup() {
  dropdb --if-exists --no-password --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" "$source_db" >/dev/null 2>&1 || true
  dropdb --if-exists --no-password --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" "$restore_db" >/dev/null 2>&1 || true
  rm -rf "$tmp_dir"
}
trap cleanup EXIT

createdb --no-password --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --maintenance-db="$PGADMIN_DATABASE" "$source_db"
createdb --no-password --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --maintenance-db="$PGADMIN_DATABASE" "$restore_db"
PGDATABASE="$source_db" psql --no-password -v ON_ERROR_STOP=1 -c \
  "CREATE TABLE backup_roundtrip (id integer PRIMARY KEY, payload text NOT NULL); INSERT INTO backup_roundtrip VALUES (7, 'verified restore payload');"

backup="$tmp_dir/roundtrip.dump"
PGDATABASE="$source_db" BACKUP_FILE="$backup" bash "$SCRIPT_DIR/backup-postgres.sh"
test -s "$backup" && test -s "$backup.sha256"
[[ "$(stat -c '%a' "$backup")" == "600" ]]
[[ "$(stat -c '%a' "$backup.sha256")" == "600" ]]

# Existing backups are never silently overwritten.
if PGDATABASE="$source_db" BACKUP_FILE="$backup" bash "$SCRIPT_DIR/backup-postgres.sh"; then
  echo "Expected backup collision to fail" >&2
  exit 1
fi

# A restore must name the exact target database as explicit confirmation.
if PGDATABASE="$restore_db" BACKUP_FILE="$backup" CONFIRM_RESTORE=YES bash "$SCRIPT_DIR/restore-postgres.sh"; then
  echo "Expected weak restore confirmation to fail" >&2
  exit 1
fi

PGDATABASE="$restore_db" BACKUP_FILE="$backup" CONFIRM_RESTORE="$restore_db" bash "$SCRIPT_DIR/restore-postgres.sh"
restored="$(PGDATABASE="$restore_db" psql --no-password -At -v ON_ERROR_STOP=1 -c "SELECT id || ':' || payload FROM backup_roundtrip")"
[[ "$restored" == "7:verified restore payload" ]]

# Corruption must be rejected before pg_restore mutates the target database.
mkdir -p "$tmp_dir/corrupt"
cp "$backup" "$tmp_dir/corrupt/corrupt.dump"
expected_hash="$(awk '{print $1}' "$backup.sha256")"
printf '%s  corrupt.dump\\n' "$expected_hash" > "$tmp_dir/corrupt/corrupt.dump.sha256"
printf 'tamper' >> "$tmp_dir/corrupt/corrupt.dump"
if PGDATABASE="$restore_db" BACKUP_FILE="$tmp_dir/corrupt/corrupt.dump" CONFIRM_RESTORE="$restore_db" bash "$SCRIPT_DIR/restore-postgres.sh"; then
  echo "Expected checksum validation to reject a modified backup" >&2
  exit 1
fi
after_rejection="$(PGDATABASE="$restore_db" psql --no-password -At -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM backup_roundtrip")"
[[ "$after_rejection" == "1" ]]

echo "PostgreSQL backup/restore integration passed: permissions, collision guard, exact-target confirmation, round-trip and corruption rejection."
