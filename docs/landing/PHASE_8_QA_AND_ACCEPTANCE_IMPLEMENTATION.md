# Phase 8 — QA and Acceptance Implementation

**Status:** IMPLEMENTATION IN PROGRESS — acceptance decisions deferred  
**Owner:** Chat 00 (gate definition/tooling); WS-07 (cross-workstream test implementation)  
**Policy:** Implement automated checks now. Do not request approvals, mark acceptance gates accepted, or merge implementation PRs in this pass.

## 1. QA execution model

QA is evidence-driven and tied to immutable source revisions. Every result must identify repository, branch, exact 40-character commit SHA, workflow run ID, test command, environment, test counts, skips/failures, artifact references and limitations. A green workflow on a different SHA is not evidence for the current head. Skipped, cancelled, timed-out or missing jobs are not passes.

## 2. Test layers

| Layer | Scope | Required implementation |
|---|---|---|
| Unit | validators, state transitions, policy, quota, adapters | focused backend/frontend suites |
| API | auth, actor resolution, ownership, status/error contracts | authenticated and unauthenticated route tests |
| Integration | persistence, migrations, task lifecycle, SSE, model/retrieval adapters | SQLite fast suite plus PostgreSQL-specific suite |
| Browser | landing route, responsive layout, companion state, voice, cards, guest/auth | Playwright journeys at desktop and mobile viewports |
| Accessibility | keyboard, names/roles, focus, contrast, reduced motion | automated checks plus manual evidence where automation is insufficient |
| Security | BOLA/IDOR, guest A0, tenant isolation, prompt injection, secrets, abuse | negative tests and secret scanning |
| Performance | API latency, bundle size, streaming and task recovery | repeatable budgets with environment recorded |
| Regression | prior defects and frozen v1.0.0 contracts | exact-head CI on each changed path |

## 3. Automated implementation delivered in this branch

- `scripts/landing_secret_scan.py` scans text source/docs/artifacts for high-confidence private-key, AWS access-key and GitHub-token patterns; supports externally supplied exact canaries through `LANDING_SECRET_CANARIES`. Matched values are never printed.
- `scripts/landing_release_gate.py` validates exact release SHA and, in production mode, PostgreSQL/TLS, exact HTTPS CORS origins, production environment and distinct minimum-length secrets.
- `scripts/landing_docs_gate.py` fails when required governance artifacts are absent or empty and accepts both numeric phase-register rows and descriptive phase labels.
- `scripts/landing_acceptance_gate.py` validates a 12-journey JSON evidence manifest, exact commit SHA, workflow run identity, test command, nonzero pass count, zero failures/skips and artifact references. It explicitly does not grant formal acceptance.
- `backend/tests/test_landing_governance_tooling.py` covers canary redaction, private-key detection, placeholders, SHA validation, production preflight and missing documentation.
- `backend/tests/test_landing_acceptance_gate.py` covers complete manifests, missing/duplicate/unknown journeys, skipped/failed tests, invalid SHAs and missing artifacts.
- `.github/workflows/landing-governance-gates.yml` is a least-privilege, read-only workflow with no deployment secrets; it executes both regression suites and gates for relevant changes.

These checks complement existing backend/PostgreSQL and frontend Playwright workflows. They do not replace application-level WS-01–WS-07 suites.

## 4. Required landing acceptance journeys

| ID | Journey | Minimum evidence |
|---|---|---|
| AG-01 | Landing renders | desktop/mobile browser, no uncaught console errors |
| AG-02 | 3D companion | model load, fallback, interaction and reduced-motion behavior |
| AG-03 | Informational assistant | permitted task, grounded response, source references and safe failure |
| AG-04 | Voice | consent, start/stop, transcript confirmation, interruption and fallback |
| AG-05 | Capability cards | server-derived metadata only; no card-driven authority |
| AG-06 | Guest A0 | allow-list works; private, mutation and capability paths deny |
| AG-07 | Principal auth | sign-in/out, expiry, revocation and resource ownership |
| AG-08 | Task lifecycle | create/read/cancel/recovery and authorized event streaming |
| AG-09 | Security | cross-actor/tenant denial, prompt injection, secret redaction and quota race |
| AG-10 | Accessibility | keyboard, focus, names, contrast, reduced motion |
| AG-11 | Performance | measured budgets on named hardware/network profile |
| AG-12 | Production smoke | deployed SHA, health/readiness, DB connectivity and rollback path |

No gate is accepted by this document. Each requires current exact-SHA evidence and later collective approval.

## 5. Implementation checklist

- [x] Add standalone security/release/docs regression tests.
- [x] Add dedicated governance CI workflow with contents: read and no secrets.
- [x] Add secret scanner that redacts matched values.
- [x] Add release metadata and production configuration preflight.
- [x] Add structural validator and regression tests for the immutable 12-journey acceptance manifest.
- [ ] Connect all WS-07 suites to the integrated candidate and ensure they run on the exact head.
- [ ] Add/verify route-by-route principal/guest negative coverage.
- [ ] Add/verify PostgreSQL multi-connection guest and shared quota tests on the current producer head.
- [ ] Complete mobile/device, voice, 3D and accessibility evidence.
- [ ] Define numeric performance budgets from agreed target hardware; do not invent thresholds.
- [ ] Publish one immutable acceptance evidence manifest from real integrated test runs.

## 6. Disposition

Chat 00-owned Phase 8 QA/evidence tooling is implemented in this branch. Application-wide acceptance remains open until the WS-07 integrated candidate and all producer-specific journeys have exact-SHA results. The manifest validator is structural; it cannot manufacture test evidence or treat a fabricated manifest as proof. Formal acceptance is deliberately deferred.
