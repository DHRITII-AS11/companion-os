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
6. Health and readiness checks are separate: readiness includes required dependencies.
7. Backups, restore evidence, monitoring, alerting and rollback instructions are release prerequisites.
8. Successful CI does not prove the target deployment environment is configured or healthy.
9. Deployment is not triggered by this implementation branch.

## 2. Implemented release controls
- `scripts/landing_release_gate.py`: exact-SHA metadata profile and production configuration profile (production environment, PostgreSQL TLS, exact HTTPS CORS origins, four distinct server-side secrets of at least 32 characters).
- `scripts/landing_release_evidence_gate.py`: fail-closed JSON manifest validator. It requires an exact candidate SHA, SHA-256 artifact digest, successful candidate-bound workflow runs for backend/PostgreSQL, frontend/browser, governance and WS-07 integrated E2E, plus passed migration, backup/restore, health/readiness, monitoring/alert, rollback and production-smoke evidence.
- `docs/landing/RELEASE_EVIDENCE_MANIFEST.example.json`: intentionally blocked starter example; it is not a release record.
- Regression tests: `backend/tests/test_landing_release_evidence_gate.py`.
- Governance CI runs the regression suite and confirms the starter manifest is rejected. CI uses no production secrets and does not deploy.

## 3. Release pipeline stages
| Stage | Automated control | External evidence still required |
|---|---|---|
| Build | backend tests, frontend production build | target runtime compatibility |
| Security | secret scan, dependency/workflow review, production config preflight | independent security assessment |
| Data | migration tests and schema validation | backup/restore drill on isolated target |
| Deploy | immutable artifact and SHA record | separately authorized deployment |
| Smoke | health/readiness, auth, guest and permitted informational journey | real hosted environment |
| Observe | error/latency/availability monitoring | alert delivery and on-call ownership |
| Rollback | documented previous artifact and migration compatibility | executed rollback/restore rehearsal |

## 4. Environment separation
- Pull-request CI uses synthetic fixtures and read-only repository permissions.
- Production credentials are not exposed to fork/untrusted pull-request workflows.
- Frontend variables may contain public API origins only; no server secret belongs in VITE_*.
- Ephemeral disks/cold starts are not production-grade always-on infrastructure.
- Local scheduler or in-process task execution is not distributed durable worker infrastructure.

## 5. Release evidence record
Use `RELEASE_EVIDENCE_TEMPLATE.md` and the machine-readable starter manifest. Every real candidate must record source SHA, artifact digest, exact-SHA workflow IDs, migration version, non-secret configuration result, backup/restore, recovery objectives, deployment target, health/readiness, smoke, monitoring, rollback, residual risks and owners. Never populate a pass without its evidence.

## 6. Implementation checklist
- [x] Exact-SHA metadata preflight.
- [x] Production configuration validation.
- [x] Regression tests and secret-safe output.
- [x] Immutable candidate-bound release evidence validator.
- [x] CI regression and negative test for blocked starter manifest.
- [x] Keep deployment secrets out of PR CI.
- [ ] Protected deployment environment and real provider configuration.
- [ ] Real immutable artifact digest and exact-head integrated workflow evidence.
- [ ] PostgreSQL migration, isolated backup/restore and rollback rehearsal.
- [ ] Authorized production smoke, monitoring and alert delivery.

## 7. Disposition
Release-control tooling is implemented. No production environment was accessed, no deployment was run and no release is authorized. Phase 6 remains BLOCKED and Phase 8 integrated evidence is incomplete; therefore Phase 9 cannot be marked release-ready or complete.
