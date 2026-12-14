# Production operations and recovery

## Release gate

- Deploy only from a commit whose GitHub Actions checks pass.
- Run the Alembic migration chain before routing traffic. Application startup also upgrades to `head`; readiness remains unhealthy until the database matches the checked-in migration head.
- Configure `ENVIRONMENT=production`, `SCHEDULER_ENABLED=true`, `API_TOKEN`, a distinct `PRINCIPAL_TOKEN_SECRET`, explicit HTTPS `CORS_ORIGINS`, explicit `TRUSTED_HOSTS`, PostgreSQL `DATABASE_URL` with TLS, and the credentials for any enabled external provider.
- Do not put secrets in frontend environment variables, resource payloads, logs or source control.

## Liveness and readiness

- `GET /health` is a liveness response.
- `GET /ready` checks database connectivity and exact Alembic head alignment. Route traffic only when it returns HTTP 200.
- The production rate limiter uses the database so counters are shared across application workers. If the database is unavailable, protected requests fail closed with HTTP 503.

## PostgreSQL backup and recovery

The scripts in `scripts/` use the standard PostgreSQL client utilities. Provide `PGHOST`, `PGPORT`, `PGUSER`, and `PGDATABASE`, plus a protected `PGPASSFILE` (or another secure libpq authentication method). Do not put database passwords in scripts, command-line arguments, repository files or logs.

Create a custom-format backup:

```sh
BACKUP_FILE=/secure/backup/location/companion-os.dump bash scripts/backup-postgres.sh
```

The backup script:
- writes to a temporary file and atomically publishes the dump and SHA-256 sidecar only after `pg_dump` succeeds;
- refuses to overwrite an existing dump or checksum unless `BACKUP_OVERWRITE=YES` is explicitly set;
- uses restrictive file permissions (`0600`) and a private umask;
- emits a checksum that restore verifies before touching the target database.

Restore is destructive to matching objects. Set `PGDATABASE` to the exact isolated target database name and repeat that exact name in `CONFIRM_RESTORE`:

```sh
PGDATABASE=companion_restore_drill \\\
CONFIRM_RESTORE=companion_restore_drill \\\
BACKUP_FILE=/secure/backup/location/companion-os.dump \\\
bash scripts/restore-postgres.sh
```

The restore script rejects PostgreSQL template/maintenance databases, requires a valid checksum sidecar and readable custom-format archive, and uses `pg_restore --single-transaction` so a failed restore does not leave a partially applied set of objects.

### Required recovery drill

Run the automated real-PostgreSQL round-trip test from the repository root against a disposable PostgreSQL instance:

```sh
bash scripts/test-postgres-backup-restore.sh
```

It creates uniquely named temporary source/target databases and verifies backup permissions, overwrite protection, explicit restore confirmation, data round-trip, checksum-tamper rejection and preservation of target data after a rejected restore. It drops only the databases it created. CI runs this drill against its PostgreSQL service.

Keep production backups off-host, encrypted at rest, access-controlled and governed by a documented retention policy. Schedule and retain periodic restore drills in the actual deployment environment. CI verifies the scripts and recovery behavior against disposable PostgreSQL; it does not verify that a production backup destination, encryption key, retention schedule or hosted database credentials are correctly configured.


### Backup retention

The pruning script operates only on `companion-os-*.dump` files directly inside a dedicated, non-symlink backup directory. It is a dry run by default:

```sh
BACKUP_DIR=/secure/backup/location BACKUP_RETENTION_DAYS=30 \\\
bash scripts/prune-postgres-backups.sh
```

Review the listed candidates, then explicitly authorize deletion of expired dump/checksum pairs:

```sh
BACKUP_DIR=/secure/backup/location BACKUP_RETENTION_DAYS=30 \\\
APPLY_PRUNE=YES CONFIRM_PRUNE=DELETE_OLDER_THAN_30_DAYS \\\
bash scripts/prune-postgres-backups.sh
```

The script accepts retention periods from 1 to 3650 days and preserves newer files. Run it from a trusted scheduler only after configuring and testing the backup destination; keep retention aligned with the service's recovery-point and legal requirements.

## Incident response

1. Use the correlation ID returned in `X-Request-ID` to connect a user report with server logs.
2. Review `/api/v1/security/audit` for owner-scoped mutation metadata.
3. If a principal's token is suspected compromised, call `POST /api/v1/auth/logout` to revoke all existing principal tokens. Reissue a token for the existing principal with `POST /api/v1/auth/tokens/rotate` using the separate master provisioning credential.
4. If provider credentials are exposed, rotate them at the provider and update the backend secret store. Do not paste credentials into tickets or chat.
5. If the database is unavailable, protected production traffic is intentionally rejected rather than bypassing rate limiting or tenant checks.

## Limitations

The built-in audit trail is application metadata, not a tamper-proof external SIEM. The rate limiter is database-backed fixed-window limiting, not a WAF or DDoS mitigation service. Notification delivery is in-app only. External penetration testing, infrastructure monitoring, provider account configuration, backup storage and restore drills must be performed in the deployment environment.
