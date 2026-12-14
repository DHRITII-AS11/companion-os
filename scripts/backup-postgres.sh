#!/usr/bin/env bash
set -euo pipefail

: "${PGHOST:?Set PGHOST}"
: "${PGPORT:=5432}"
: "${PGUSER:?Set PGUSER}"
: "${PGDATABASE:?Set PGDATABASE}"
command -v pg_dump >/dev/null 2>&1 || { echo "pg_dump is required" >&2; exit 1; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required" >&2; exit 1; }

umask 077
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
output="${BACKUP_FILE:-./companion-os-${stamp}.dump}"
checksum="${output}.sha256"
directory="$(dirname "$output")"
mkdir -p "$directory"
[[ ! -e "$output" && ! -e "$checksum" ]] || {
  [[ "${BACKUP_OVERWRITE:-}" == "YES" ]] || {
    echo "Backup path already exists; choose a new BACKUP_FILE or set BACKUP_OVERWRITE=YES" >&2
    exit 1
  }
}
tmp_dump="$(mktemp "$directory/.companion-os-backup.XXXXXX")"
tmp_sum="$(mktemp "$directory/.companion-os-checksum.XXXXXX")"
cleanup() { rm -f "$tmp_dump" "$tmp_sum"; }
trap cleanup EXIT

pg_dump --no-password --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE" \
  --format=custom --no-owner --no-acl --file="$tmp_dump"
test -s "$tmp_dump"
sha256sum "$tmp_dump" | sed "s|$tmp_dump|$(basename "$output")|" > "$tmp_sum"
chmod 600 "$tmp_dump" "$tmp_sum"
mv -f "$tmp_dump" "$output"
mv -f "$tmp_sum" "$checksum"
chmod 600 "$output" "$checksum"
printf 'Backup created: %s\n' "$output"
printf 'Checksum: %s\n' "$checksum"
