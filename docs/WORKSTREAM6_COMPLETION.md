# Workstream 6 — Security, Reliability & Platform Quality

**Implementation branch:** `fix/stage-6-security-reliability-quality` (stacked on the validated Stage 5 head)  
**Purpose:** Release-gate hardening for authentication, principal isolation, database integrity, API boundaries, recovery, automated verification, browser workflows and dependency/documentation quality.  
**Product boundary:** Companion OS remains a local-first personal growth OS. The principal boundary is defensive isolation; this work does not claim a supported public multi-tenant SaaS, RBAC administration product or real-time collaboration service.

## 6.1 Authentication & Authorization

Implemented:
- Signed, expiring principal bearer tokens with fixed algorithm, issuer, audience, subject, temporal and token-version validation.
- Active-principal lookup on every authenticated request; logout and token rotation revoke prior sessions.
- Separate master provisioning credential and principal-token signing secret.
- Master `API_TOKEN` accepted as a legacy local session only in development/test. Staging and production reject it on ordinary user routes; provisioning and token rotation remain its only intended operations.
- Token rotation fails closed when master and signing secrets are reused.
- Principal provisioning normalizes handles and rejects whitespace-only display names.
- Route inventory regression test ensures every versioned API route has a principal dependency or a documented signature/state-based public boundary.

Verification:
- Provision, authenticate, inactive principal, token revoke/rotate, weak/reused secrets, staging credential rejection and public-route boundary tests.

## 6.2 Principal / Tenant Isolation

Implemented:
- Request-scoped SQLAlchemy principal context, owner assignment on insert, owner filters on reads and owner-only bulk update/delete.
- Child message and workflow-step inserts must reference a parent owned by the active principal.
- Shared catalogue/feed resources are explicitly allowlisted for read access and are immutable to principal-scoped sessions.
- Resource, conversation, memory, workflow, Daily OS evidence/consent, ledger, notification and security-audit records use owner boundaries.
- File-backed character audio/alignment downloads verify the requesting principal's resource ownership.
- The product remains single-user by specification; no claim of complete public tenant lifecycle, tenant administration or SaaS RBAC is made.

Verification:
- Cross-principal API and ORM tests, identity-map cache isolation, child-parent injection rejection, shared-catalogue immutability, OAuth callback principal binding and private-file access tests.

## 6.3 Database & Migrations

Implemented:
- Alembic versioned schema, owner foreign keys, uniqueness/idempotency constraints and SQLite foreign-key enforcement.
- Production readiness checks database connectivity and exact migration-head alignment; production startup does not silently rely on `create_all`.
- SQLite fresh-install migration tests verify owner references and reject nonexistent owners.
- PostgreSQL 16 migration integration is part of GitHub Actions.
- PostgreSQL backup and destructive restore scripts require secure libpq credentials and explicit restore confirmation.

Verification:
- SQLite migration suite and PostgreSQL migration integration run in CI.
- Shell syntax validation covers backup/restore scripts.

External acceptance:
- A successful isolated PostgreSQL backup/restore drill, production data migration rehearsal and recovery-time measurement remain deployment gates.

## 6.4 API & File Security

Implemented:
- Authentication inventory test for all `/api/v1` routes, with narrowly enumerated OAuth callback and signed payment-webhook exceptions.
- Recursive rejection of credential-like keys in ordinary resource payloads.
- Request and streamed-body size limits, separate bounded knowledge/media upload limits, request correlation IDs and no-store security response headers.
- Production CORS allowlist, trusted-host enforcement, HTTPS redirect/HSTS and database-backed shared rate limiting that fails closed when unavailable.
- OAuth state is signed, expiring and one-time; provider tokens are encrypted at rest.
- Character audio and alignment file reads are owner-scoped; code execution remains Docker-gated with no host fallback.

Verification:
- Route-auth inventory, request-size, payload-secret, OAuth-state/token ownership, webhook-signature, private-file isolation and live sandbox tests.

## 6.5 Reliability & Recovery

Implemented:
- Separate liveness (`/health`) and readiness (`/ready`) endpoints.
- Readiness checks database and Alembic head before traffic is accepted.
- Shared production rate limiting fails closed rather than bypassing controls during database failure.
- Agent execution uses persisted checkpoints, compare-and-swap plan claims, explicit approval, cancellation, failed-step correction and conservative recovery that does not replay uncertain side effects.
- Backup and restore scripts include safe credential handling and destructive-operation confirmation.

Verification:
- Agent concurrency/recovery tests, database migration checks, live sandbox checks and operational script syntax checks.

External acceptance:
- Target-topology scheduler restart/retry, PostgreSQL restore drill, off-host encrypted backup retention, monitoring/alerting and incident-response exercise remain deployment gates.

## 6.6 Automated Test Quality

Implemented:
- Backend unit/API/ownership/privacy/integration regression suites.
- CI includes Python compilation, shell syntax, live Docker sandbox checks, real scanned-PDF OCR, full backend/SQLite migration tests, PostgreSQL migration integration and frontend production build.
- Workstream 6 adds authentication hardening regression coverage and Playwright browser acceptance tests.

CI acceptance is tied to the exact source commit; skipped tests and environment-gated checks are reported rather than counted as passed.

## 6.7 Real Browser Testing

Implemented:
- Playwright Chromium suite includes mocked UI-contract/accessibility journeys and a separate live FastAPI + SQLite browser smoke path.
- The Playwright web servers start the backend in `ENVIRONMENT=test` with a fresh SQLite database and the frontend Vite development server; CI installs the exact backend lock before launching either workflow.
- Tests cover primary navigation, accessible destination names, active-route state, keyboard activation, responsive narrow viewport, backend error recovery and a real persisted Growth goal create/reload journey.
- The live smoke path uses only the reserved test/local principal and never uses production credentials. Mocked tests remain explicitly distinguished from the live persistence journey.

External acceptance:
- Full manual browser/device matrix, assistive-technology review and all major feature-specific end-to-end journeys remain release QA, not CI claims.

## 6.8 Dependency & Documentation Quality

Implemented:
- Playwright runner is pinned to an exact version.
- Frontend direct dependencies and development dependencies in `frontend/package.json` are pinned to exact versions matching the committed `frontend/package-lock.json`; floating `latest` and semver ranges were removed.
- Added stable `npm run test:e2e` and `npm run test:e2e:ui` scripts so local and CI browser acceptance use the same declared commands.
- Frontend CI installs the committed exact-version dependency graph with `npm ci`; `package.json` direct dependencies match the lockfile root exactly.
- Backend CI installs the committed exact-version `requirements-lock.txt` on Python 3.11 before compilation and tests. The Dev Container uses the same backend lock and frontend `npm ci` command.
- Setup, API, security, architecture, operations, database, data-lifecycle, sandbox and workstream completion boundaries are documented.
- Documentation explicitly distinguishes code/CI verification from external provider, runtime and production acceptance.

Reproducibility boundary:
- The backend lock pins exact package versions but does not yet include artifact hashes. The frontend lock records registry integrity hashes for resolved packages. CI enforces both committed lockfiles; hash-verified backend supply-chain enforcement remains a future hardening layer.

## Required CI commands and gates

Backend:
```bash
cd backend
PYTHONPATH=. python -m pytest -q
python -m compileall -q app
```

Frontend:
```bash
cd frontend
npm ci
npm run build
npm run test:e2e
```

The GitHub Actions workflow additionally runs live Docker sandbox, scanned-PDF OCR and PostgreSQL migration integration checks.

## Completion decision

The application-level security controls, principal isolation, migration checks, API safeguards, recovery mechanisms, automated regression suite and browser workflow tests are implemented. The source-branch CI run must pass on the final Workstream 6 commit before this workstream can be marked repository-verified.

This is not a deployment approval. A hash-pinned backend dependency lock, target-environment restore drill, external penetration/security review, monitoring/alerting, real OAuth/payment-provider tests, browser/device accessibility matrix and production operations rehearsal remain explicit release gates.
