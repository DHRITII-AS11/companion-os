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

## PostgreSQL backup

The scripts in `scripts/` use the standard PostgreSQL client utilities and require `PGHOST`, `PGPORT`, `PGUSER`, `PGDATABASE`, and a protected `PGPASSFILE` (or another secure libpq authentication method). Never put a database password in the script or command line.

Create a custom-format backup:

```sh
bash scripts/backup-postgres.sh
```

Restore is destructive to matching objects and requires an explicit confirmation:

```sh
CONFIRM_RESTORE=YES BACKUP_FILE=/secure/path/companion-os.dump bash scripts/restore-postgres.sh
```

Store backups outside the application host, encrypt them at rest, restrict access, define retention and test restoration on an isolated database. A backup file existing is not proof that it is restorable.

## Incident response

1. Use the correlation ID returned in `X-Request-ID` to connect a user report with server logs.
2. Review `/api/v1/security/audit` for owner-scoped mutation metadata.
3. If a principal's token is suspected compromised, call `POST /api/v1/auth/logout` to revoke all existing principal tokens. Reissue a token for the existing principal with `POST /api/v1/auth/tokens/rotate` using the separate master provisioning credential.
4. If provider credentials are exposed, rotate them at the provider and update the backend secret store. Do not paste credentials into tickets or chat.
5. If the database is unavailable, protected production traffic is intentionally rejected rather than bypassing rate limiting or tenant checks.

## Limitations

The built-in audit trail is application metadata, not a tamper-proof external SIEM. The rate limiter is database-backed fixed-window limiting, not a WAF or DDoS mitigation service. Notification delivery is in-app only. External penetration testing, infrastructure monitoring, provider account configuration, backup storage and restore drills must be performed in the deployment environment.
