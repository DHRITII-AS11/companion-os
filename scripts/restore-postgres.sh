#!/usr/bin/env bash
set -euo pipefail

: "${BACKUP_FILE:?Set BACKUP_FILE to a verified custom-format dump}"
: "${PGHOST:?Set PGHOST}"
: "${PGPORT:=5432}"
: "${PGUSER:?Set PGUSER}"
: "${PGDATABASE:?Set PGDATABASE (the exact restore target)}"

case "$PGDATABASE" in
  template0|template1|postgres)
    echo "Refusing to restore into a PostgreSQL template or maintenance database" >&2
    exit 1
    ;;
esac
[[ "${CONFIRM_RESTORE:-}" == "$PGDATABASE" ]] || {
  echo "Destructive restore blocked. Set CONFIRM_RESTORE to the exact PGDATABASE value: $PGDATABASE" >&2
  exit 1
}
command -v pg_restore >/dev/null 2>&1 || { echo "pg_restore is required" >&2; exit 1; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required" >&2; exit 1; }

# Refuse symlinks to avoid validating one path while restoring through another.
[[ -f "$BACKUP_FILE" && ! -L "$BACKUP_FILE" && -s "$BACKUP_FILE" ]] || {
  echo "Backup must be a non-empty regular file, not a symlink" >&2
  exit 1
}
checksum="${BACKUP_FILE}.sha256"
[[ -f "$checksum" && ! -L "$checksum" && -s "$checksum" ]] || {
  echo "Checksum sidecar must be a non-empty regular file, not a symlink" >&2
  exit 1
}
backup_dir="$(dirname -- "$BACKUP_FILE")"
checksum_name="$(basename -- "$checksum")"
(
  cd -- "$backup_dir"
  sha256sum --check -- "$checksum_name"
)
# Validate archive structure before connecting to or mutating the target DB.
pg_restore --list "$BACKUP_FILE" >/dev/null

# One transaction prevents a partially restored target if any object fails.
pg_restore --no-password --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE" \
  --clean --if-exists --no-owner --no-acl --exit-on-error --single-transaction "$BACKUP_FILE"

printf 'Restore completed into database: %s\\n' "$PGDATABASE"
