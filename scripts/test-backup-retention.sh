#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

expired="$tmp/companion-os-expired.dump"
recent="$tmp/companion-os-recent.dump"
printf 'old dump' > "$expired"
printf 'old checksum' > "$expired.sha256"
printf 'recent dump' > "$recent"
touch -d '3 days ago' "$expired" "$expired.sha256"

BACKUP_DIR="$tmp" BACKUP_RETENTION_DAYS=1 bash "$SCRIPT_DIR/prune-postgres-backups.sh"
test -s "$expired" && test -s "$expired.sha256"

if BACKUP_DIR="$tmp" BACKUP_RETENTION_DAYS=1 APPLY_PRUNE=YES CONFIRM_PRUNE=YES bash "$SCRIPT_DIR/prune-postgres-backups.sh"; then
  echo "Expected weak prune confirmation to fail" >&2
  exit 1
fi
test -s "$expired" && test -s "$expired.sha256"

BACKUP_DIR="$tmp" BACKUP_RETENTION_DAYS=1 APPLY_PRUNE=YES CONFIRM_PRUNE=DELETE_OLDER_THAN_1_DAYS bash "$SCRIPT_DIR/prune-postgres-backups.sh"
test ! -e "$expired" && test ! -e "$expired.sha256"
test -s "$recent"
echo "Backup retention safety tests passed: dry-run, confirmation guard, paired deletion and recent-file preservation."
