#!/usr/bin/env bash
set -euo pipefail

: "${BACKUP_FILE:?Set BACKUP_FILE to a verified custom-format dump}"
: "${PGHOST:?Set PGHOST}"
: "${PGPORT:=5432}"
: "${PGUSER:?Set PGUSER}"
: "${PGDATABASE:?Set PGDATABASE (the exact restore target)}"
[[ "$PGDATABASE" != "template0" && "$PGDATABASE" != "template1" && "$PGDATABASE" != "postgres" ]] || {
  echo "Refusing to restore into a PostgreSQL template or maintenance database" >&2
  exit 1
}
[[ "${CONFIRM_RESTORE:-}" == "$PGDATABASE" ]] || {
  echo "Destructive restore blocked. Set CONFIRM_RESTORE to the exact PGDATABASE value: $PGDATABASE" >&2
  exit 1
}
command -v pg_restore >/dev/null 2>&1 || { echo "pg_restore is required" >&2; exit 1; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required" >&2; exit 1; }
test -s "$BACKUP_FILE"
checksum="${BACKUP_FILE}.sha256"
[[ -s "$checksum" ]] || { echo "checksum sidecar is required; create backups with scripts/backup-postgres.sh" >&2; exit 1; }
(cd "$(dirname "$BACKUP_FILE")" && sha256sum --check "$(basename "$checksum")")
pg_restore --list "$BACKUP_FILE" >/dev/null

# One transaction prevents a partially restored target if any object fails.
pg_restore --no-password --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE" \
  --clean --if-exists --no-owner --no-acl --exit-on-error --single-transaction "$BACKUP_FILE"

printf 'Restore completed into database: %s\n' "$PGDATABASE"
