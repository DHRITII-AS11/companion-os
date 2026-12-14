#!/usr/bin/env bash
set -euo pipefail

[[ "${CONFIRM_RESTORE:-}" == "YES" ]] || { echo "Set CONFIRM_RESTORE=YES to confirm destructive restore" >&2; exit 1; }
: "${BACKUP_FILE:?Set BACKUP_FILE to a verified custom-format dump}"
: "${PGHOST:?Set PGHOST}"
: "${PGPORT:=5432}"
: "${PGUSER:?Set PGUSER}"
: "${PGDATABASE:?Set PGDATABASE}"

command -v pg_restore >/dev/null 2>&1 || { echo "pg_restore is required" >&2; exit 1; }
test -s "$BACKUP_FILE"
[[ -s "$BACKUP_FILE.sha256" ]] || { echo "A checksum sidecar is required; create backups with scripts/backup-postgres.sh" >&2; exit 1; }
(cd "$(dirname "$BACKUP_FILE")" && sha256sum --check "$(basename "$BACKUP_FILE").sha256")
pg_restore --list "$BACKUP_FILE" >/dev/null

pg_restore --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE" \
  --clean --if-exists --no-owner --no-acl --exit-on-error "$BACKUP_FILE"

printf 'Restore completed into database: %s\n' "$PGDATABASE"
