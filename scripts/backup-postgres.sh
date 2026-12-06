#!/usr/bin/env bash
set -euo pipefail

: "${PGHOST:?Set PGHOST}"
: "${PGPORT:=5432}"
: "${PGUSER:?Set PGUSER}"
: "${PGDATABASE:?Set PGDATABASE}"

command -v pg_dump >/dev/null 2>&1 || { echo "pg_dump is required" >&2; exit 1; }
umask 077
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
output="${BACKUP_FILE:-./companion-os-${stamp}.dump}"
mkdir -p "$(dirname "$output")"

pg_dump --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE" \
  --format=custom --no-owner --no-acl --file="$output"

test -s "$output"
sha256sum "$output" > "$output.sha256"
chmod 600 "$output" "$output.sha256"
printf 'Backup created: %s\n' "$output"
printf 'Checksum: %s\n' "$output.sha256"
