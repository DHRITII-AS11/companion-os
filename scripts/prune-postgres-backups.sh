#!/usr/bin/env bash
set -euo pipefail

: "${BACKUP_DIR:?Set BACKUP_DIR to the dedicated backup directory}"
: "${BACKUP_RETENTION_DAYS:?Set BACKUP_RETENTION_DAYS to an integer >= 1}"
[[ "$BACKUP_RETENTION_DAYS" =~ ^[0-9]+$ ]] || { echo "BACKUP_RETENTION_DAYS must be an integer" >&2; exit 1; }
(( BACKUP_RETENTION_DAYS >= 1 && BACKUP_RETENTION_DAYS <= 3650 )) || {
  echo "BACKUP_RETENTION_DAYS must be between 1 and 3650" >&2
  exit 1
}
[[ -d "$BACKUP_DIR" && ! -L "$BACKUP_DIR" ]] || {
  echo "BACKUP_DIR must be an existing, non-symlink directory" >&2
  exit 1
}
minutes="$((BACKUP_RETENTION_DAYS * 1440))"
mode="${APPLY_PRUNE:-NO}"
[[ "$mode" == "YES" || "$mode" == "NO" ]] || { echo "APPLY_PRUNE must be YES or NO" >&2; exit 1; }
if [[ "$mode" == "YES" ]]; then
  expected="DELETE_OLDER_THAN_${BACKUP_RETENTION_DAYS}_DAYS"
  [[ "${CONFIRM_PRUNE:-}" == "$expected" ]] || {
    echo "Prune blocked. Set CONFIRM_PRUNE=$expected to delete expired backup pairs." >&2
    exit 1
  }
fi

found=0
while IFS= read -r -d '' dump; do
  found=1
  checksum="${dump}.sha256"
  printf '%s\n' "Expired backup: $dump"
  if [[ "$mode" == "YES" ]]; then
    rm -f -- "$dump" "$checksum"
    printf '%s\n' "Deleted backup and checksum sidecar."
  fi
done < <(find "$BACKUP_DIR" -maxdepth 1 -type f -name 'companion-os-*.dump' -mmin "+$minutes" -print0)

if [[ "$found" == "0" ]]; then
  echo "No backups older than $BACKUP_RETENTION_DAYS day(s) found."
elif [[ "$mode" == "NO" ]]; then
  echo "Dry run only. Set APPLY_PRUNE=YES and the exact CONFIRM_PRUNE value to delete expired pairs."
fi
