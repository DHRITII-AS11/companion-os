# Phase 9 — Release and Deployment Implementation

**Status:** IMPLEMENTATION IN PROGRESS — no release authorized  
**Owner:** Chat 00  
**Policy:** Implement repeatable release controls. Do not deploy, merge, request approval or expose production secrets in this phase.

## 1. Release invariants

1. A release candidate is identified by one exact 40-character commit SHA; mutable branch names are not release identities.
2. Production database connectivity must use PostgreSQL with TLS.
3. CORS must list exact HTTPS origins; wildcard origins are prohibited.
4. Production secrets are distinct, sufficiently strong, server-side only and never copied into frontend build variables.
5. Database migrations are tested against the supported PostgreSQL version before deployment.
6. Health and readiness checks are separate: health indicates process liveness; readiness includes required dependencies.
7. Backups, restore evidence, monitoring, alerting and rollback instructions are release prerequisites.
8. Successful CI does not prove the target deployment environment is configured or healthy.
9. Deployment is not triggered by this implementation branch.

## 2. Implemented preflight

scripts/landing_release_gate.py supports:
- --profile metadata: requires an exact commit SHA from COMPANION_RELEASE_SHA or GITHUB_SHA.
- --profile production: additionally requires ENVIRONMENT=production, PostgreSQL DATABASE_URL with explicit TLS, exact HTTPS CORS_ORIGINS, and four distinct secrets (API_TOKEN, PRINCIPAL_TOKEN_SECRET, OAUTH_STATE_SECRET, TOKEN_ENCRYPTION_KEY) of at least 32 characters.

The script reports variable names and validation failures only. It never prints secret values. Production mode is intentionally not run in ordinary pull-request CI because production secrets must not be available to untrusted PR code.

## 3. Release pipeline stages

| Stage | Automated control | External evidence still required |
|---|---|---|
| Build | backend compile/tests, frontend production build | target runtime compatibility |
| Security | secret scan, dependency/workflow review, production config preflight | independent security assessment |
| Data | migration tests and schema validation | backup/restore drill on isolated target |
| Deploy | immutable artifact and SHA record | authorized deployment action |
| Smoke | health/readiness, auth, guest and permitted informational journey | real hosted environment |
| Observe | error/latency/availability monitoring | alert delivery and on-call ownership |
| Rollback | documented previous artifact and migration compatibility | executed rollback/restore rehearsal |

## 4. Environment separation

- Pull-request CI uses synthetic fixtures and read-only repository permissions.
- Production credentials are not exposed to fork/untrusted pull-request workflows.
- Frontend variables may contain public API origins only; no server secret belongs in VITE_*.
- Hosted pilot services with ephemeral disks or cold starts must not be represented as production-grade always-on infrastructure.
- Local scheduler or in-process task execution must not be described as distributed durable workers.

## 5. Release evidence record

Every candidate must record exact source SHA and artifact digest; successful workflow run IDs for that SHA; migration version and PostgreSQL result; environment/config validation without secret values; backup/restore result and recovery objectives; deployment target and health/readiness; smoke tests, monitoring and rollback reference; known risks and owners.

Use docs/landing/RELEASE_EVIDENCE_TEMPLATE.md for the record.

## 6. Implementation checklist

- [x] Add exact-SHA metadata preflight.
- [x] Add production configuration validation for database TLS, CORS and secret separation.
- [x] Add automated regression tests for release preflight.
- [x] Keep deployment secrets out of the new PR workflow.
- [ ] Wire production preflight into a protected deployment environment after maintainers configure it; never grant secrets to PR workflows.
- [ ] Verify actual provider/hosting configuration and immutable artifact digest.
- [ ] Execute backup/restore and rollback rehearsal.
- [ ] Execute production smoke and monitoring checks after authorized deployment.

## 7. Disposition

Release-control implementation is added. No deployment was run, no environment was accessed and no release is authorized. Target-environment evidence and final release approval remain for the collective final pass.
