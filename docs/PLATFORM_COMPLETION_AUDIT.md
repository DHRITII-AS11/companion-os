# Companion OS — Platform Completion Audit

**Status:** Active engineering gate — not a completion declaration.  
**Scope:** Complete the local-first personal growth platform described in `docs/PRODUCT_SPEC.md` before deployment. The product remains a personal OS; this audit does not silently expand it into a public multi-user SaaS or promise real-time team collaboration.

## Verified baseline

At commit `2933d16f321458fed09ca9d815f8a6efc8bce56c`:

- GitHub Actions passed: 237 backend tests (3 live-only tests skipped in the general suite), 3 live Docker sandbox tests, 5 SQLite migration tests, PostgreSQL migration integration, frontend production build and operational shell-script syntax checks.
- Backend modules and frontend surfaces exist for the Personal AI Kernel, Academy, Daily OS, Engineering Arena/Lab, Project Forge, Creator Studio, Agent Runtime, Character Studio, Knowledge Library, Intelligence Hub, Business Intelligence, Growth Analytics, Proactive Notifications and Security Operations.
- The passing CI run verifies repository tests/builds. It does **not** prove that external credentials, Docker/Blender/FFmpeg runtimes, browser accessibility, provider app approvals, production infrastructure or a restore drill have been tested.

## Product-completion workstreams

### P0 — User-facing platform integrity

- [ ] Audit every navigation destination and primary action for a complete create/read/update/delete or end-to-end workflow, persistence, loading/empty/error states and usable recovery.
- [x] Reconcile identity UX with the principal-token model: current principal identity, separate principal-token storage, one-time master-authorized local-session rotation, explicit sign-out/revocation and recoverable expired-token errors are exposed in Settings.
- [x] Remove the hard-coded “LOCAL SYSTEM” state and refresh the README, architecture, API/security guides and live 22-phase capability tracker to match the current code and CI boundary.
- [ ] Verify that all user-facing routes use the configured API base URL and that errors, timeouts and retry states are consistent.
- [ ] Complete keyboard navigation, accessible names/focus states, responsive layouts and contrast checks for all major surfaces.

### P1 — Core learning and intelligence loops

- [ ] Verify the full learning loop: goal/profile → recommendation → real lesson/challenge → assessed outcome → evidence → skill-state update → rescheduled next action.
- [x] Add owner-namespaced notification idempotency and cross-principal regression coverage for identical client idempotency keys.
- [x] Reserve external creator publication with an atomic state transition before provider calls; ambiguous provider failures enter an `outcome_unknown` state and require explicit reconciliation rather than blind retry.
- [ ] Complete end-to-end browser acceptance for the learning loop, creator provider recovery and multi-instance scheduler behavior.
- [x] Add optional scanned-PDF OCR through PyMuPDF/Pillow/Tesseract, bounded to six image pages, three seconds per page and three million rendered pixels per page; preserve page-level extraction provenance and return explicit 503/413/422 errors.\n- [ ] Verify OCR quality, language packs and throughput on the supported target machine and representative learner scans.
- [ ] Keep open-response quiz scoring advisory unless a validated semantic grader is available; clearly label keyword-coverage feedback and prevent it from being treated as verified mastery.
- [x] Add canonical URL normalization, tracking-parameter removal, cross-feed deduplication/source attribution, Atom/RSS date parsing and publication-recency/freshness ranking. Independent fact verification remains explicitly unclaimed.
- [ ] Evaluate recommendation and retention quality against longitudinal learner outcomes; current small per-principal pass-probability model remains experimental and low-confidence.

### P2 — Engineering, projects and agents

- [x] Add live CI execution for Python, C and JavaScript Docker containers; verify non-root UID, read-only submitted source, disabled Python network and real compiler/runtime output.\n- [ ] Complete target-machine verification of CPU, memory, process, wall-clock/kill cleanup, image provenance and production worker isolation; CI does not replace this.
- [x] Add live CI coverage for C, Python and JavaScript execution; SQL read-only authorizer and mutation rejection are covered by backend tests.\n- [ ] Add explicit live negative tests for missing compiler/runtime images, malicious source and sandbox timeout cleanup.
- [ ] Validate Project Forge artifact editing, multi-file execution, test-result persistence, evidence lineage and partial GitHub publish recovery.
- [ ] Validate Video & Reels Studio export, audio/subtitle synchronization, render retry and cleanup on supported target hardware; local render-job code is not proof of runtime completeness.
- [ ] Validate 3D character assets, rig/morph targets, authored animation clips and speech alignment in the actual Three.js/Blender/FFmpeg environment.
- [ ] Complete the Learn & Earn skill → verified portfolio → opportunity journey without implying guaranteed income.
- [ ] Complete Developer Studio project delivery, provenance, multi-file execution and preview isolation.
- [ ] Keep Social & Community deferred until a separate approved product scope, identity/privacy model and moderation/threat design exist.
- [ ] Validate agent plan approval, step checkpointing, cancellation, retry and recovery. Durable distributed workers/leases remain a separate infrastructure capability; do not describe in-process work as distributed autonomous execution.
- [ ] Verify interactive workspace adapters in a real browser and test iframe/preview isolation.

### P3 — Companion and creator experience

- [ ] Run Blender asset generation and inspect the exported GLB in the actual Three.js viewer; the procedural avatar is a fallback, not the final authored companion asset.
- [ ] Validate skeleton, facial morph targets, expression/gesture clips, audio interruption and viseme timing. Generated speech timing must remain labelled estimated unless aligned.
- [ ] Run FFmpeg render, subtitle/audio export and Montreal Forced Aligner workflows on supported target machines; verify job retry and partial-output cleanup.
- [ ] Test each configured OAuth/publishing provider in its test/private workflow. Keep publishing review-first and explicit-confirmation.
- [x] Add connection status, reconnect and principal-scoped local credential removal controls for GitHub, Google, LinkedIn and Meta. Remote OAuth grants must still be revoked in each provider's account settings; provider-specific live error recovery remains a target-account test.

### P4 — Business, proactive and analytics workflows

- [ ] Test billing end-to-end in Razorpay test mode: order, signature verification, captured payment, webhook replay, subscription activation/renewal/cancellation, refund and ledger reconciliation.
- [ ] Keep Marketplace deferred until buyer/seller roles, listings, entitlements, fees, refunds, disputes, fraud controls and moderation are explicitly approved; no marketplace capability is currently claimed.
- [x] Verify invoice draft → issued → paid/void transition guards, exactly-once income posting and currency-separated integer-minor-unit summaries in backend regression tests; keep the ledger explicitly separate from statutory accounting/tax compliance.
- [ ] Verify scheduler restart/retry behavior and duplicate prevention across multiple application instances. In-app notification delivery is the implemented baseline; external push/email/SMS are optional adapters, not assumed.
- [x] Add browser acceptance coverage for explicit consent opt-in/out, retention preference updates, scoped JSON export and confirmed behavioural-data erasure; backend tests cover retention cleanup and owner boundaries.
- [x] Keep predictive growth claims disabled until validated against adequate longitudinal evidence; the growth API and UI now expose descriptive activity only.

### P5 — Release-quality engineering

- [ ] Audit ownership and cross-principal isolation for every private domain record, not only Daily OS. The product specification remains single-user; no public SaaS/RBAC claim is made.
- [ ] Add end-to-end browser tests for the critical journeys above and accessibility smoke tests.
- [x] Pin all frontend direct dependencies exactly to the committed npm lockfile and expose consistent Playwright scripts; retain the exact-version backend requirements lock and clean-environment CI installation. Backend artifact hashes remain a future supply-chain hardening item.
- [ ] Reconcile README, API reference, architecture, implementation tracker and operations guide with the actual code and latest CI.
- [ ] Preserve database migration upgrade/downgrade tests and document supported PostgreSQL versions.
- [ ] Complete external security assessment, production backup/restore drill, monitoring/alerting and provider verification in the actual deployment environment.

## Critical acceptance journeys

1. **Learn:** create goal → receive evidence-based recommendation → open Academy lesson → complete it → attempt linked Engineering Arena assessment → see evidence/mastery update → receive an adjusted next action.
2. **Build:** create Project Forge project → edit files → execute in isolated sandbox → persist results/artifacts → attach proof to portfolio → optionally publish with explicit confirmation.
3. **Create:** draft → revise → review → mark Ready → connect provider → preview target → explicitly publish → reconcile provider result without duplicate posts.
4. **Operate:** configure consent → inspect learner state → schedule/fail/reschedule work → receive and snooze notification → export or erase behavioural evidence.
5. **Earn:** create ledger entry/invoice → issue and mark paid → reconcile a verified test payment/refund → inspect currency-safe financial summary and subscription quotas.
6. **Recover:** expire/revoke a session → recover access securely → restart scheduler/worker → retry a failed operation without duplicating completed side effects → restore a backup in an isolated database.

## Completion rule

A workstream is complete only when its real user workflow is connected to persistence, validation, permissions, error handling, UI, tests and current documentation. A passing unit test, placeholder screen, generated plan, self-reported status or credential-gated code path alone is not sufficient.

Deployment-specific actions (real credentials, provider approval, target-machine media/Docker verification, infrastructure monitoring, restore drills and independent security review) must be reported separately. They cannot be represented as completed by repository CI.


## P1–P3 implementation notes

The ecosystem map in `docs/18_ECOSYSTEM_ARCHITECTURE_MAP.md` is the authoritative boundary between local implementation and unverified completion. P1 has substantial local code across Arena, Creator Studio, Productivity, Knowledge & Research and Integrations, but full journey/browser/provider acceptance remains open. P2 media and 3D features remain runtime-gated; Learn & Earn and Developer Studio remain end-to-end acceptance work; Social & Community is outside the current single-user product scope. P3 finance has local ledger/invoice/payment foundations with Razorpay test-mode verification open; Marketplace is deferred pending product approval and a trust/moderation model.

## Execution update — 14 December 2026

The following repository changes are now present on `feature/companion-os-modular-platform`; they remain subject to exact-head CI and the completion rule above.

- **COS-09 Blender exporter:** fixed animation frame selection to use the Blender scene API and removed the obsolete weighted-normal modifier. The live Blender 4.0.2 runner then exposed an unsupported glTF exporter option; the exporter now uses `use_selection`. The latest run must still prove that the GLB is generated and passes structural checks for a skin, animation clips and morph targets.
- **COS-08/COS-09 media runtime:** CI installs Blender and FFmpeg and runs real export/encoding smoke tests. This proves only the CI runner environment; visual inspection in the deployed Three.js viewer and target-machine compatibility remain open.
- **P1 learner acceptance:** added a persisted goal → Academy recommendation → ordered learning stages → hidden-test Engineering Arena attempt → verified Practice evidence → project submission → reviewer approval journey. The exact-head backend suite must confirm this journey.
- **P1 creator safety:** publication attempts now claim the draft atomically and ambiguous provider outcomes require explicit reconciliation before retry. Regression coverage is present; real provider account verification remains external.
- **P1 notifications:** idempotency keys are owner-namespaced and cross-principal collision/isolation coverage is present.
- **P1 Knowledge & Research:** ingestion, provenance, grounded retrieval, quiz history and document-derived learning paths have workflow tests; broader adversarial corpus and retrieval-quality evaluation remain open.
- **P2 Developer Studio:** workspace/task parent-child lifecycle and generic-resource invariant tests cover the local workflow foundation. Multi-file project delivery, real browser preview isolation and partial GitHub publish recovery remain acceptance gates.
- **P3 payment reconciliation:** added regression cases for multiple partial refunds reaching a full refund, duplicate refund IDs under distinct webhook event IDs, exactly-once refund ledger entries and mismatched refund amounts entering manual review. These tests are not considered passed until the latest CI run is green.
- **Scope controls:** Cloudflare and Render deployment work remains intentionally skipped. Social & Community and Marketplace remain deferred under the approved single-user product boundary; no public multi-user or multi-vendor capabilities are claimed.

**Current release status:** implementation and acceptance coverage have advanced, but P1–P3 are not release-approved. Do not merge until exact-head backend, PostgreSQL migration, frontend build and browser acceptance checks pass, and all external provider/target-machine gates are explicitly reported.

## Database completion register — 14 December 2026

This register consolidates the database work discussed across the security, migration, finance, privacy and operations workstreams. It separates repository controls from deployment-only verification.

### Already implemented in the feature branch

- [x] SQLAlchemy persistence for resources, conversations/messages, memories, workflows/steps, identity registry, activity/consent history, business ledger, notifications, webhook inbox, security audit metadata and shared rate-limit buckets.
- [x] Principal-aware ORM SELECT/UPDATE/DELETE criteria, Session.get identity-map protection, owner assignment for new rows, parent checks for message/workflow-step children, and immutable shared catalogue resources.
- [x] Fail-closed registry test: every mapped model with an owner_id must appear in the principal-scope policy.
- [x] Alembic migration chain with fresh-install, legacy activity backfill, identity registry, legacy owner backfill, owner foreign keys and business/proactive/security tables.
- [x] PostgreSQL and SQLite migration execution in CI; migration suite covers fresh upgrade/downgrade round trip, legacy backfill and identity/ownership adoption.
- [x] Database uniqueness for activity idempotency, ledger external references and notification event keys; indexes for owner/time, owner/type and notification due-state lookups.
- [x] SQLite foreign-key enforcement in test connections and explicit reset handling for migration-added constraints.
- [x] Database-backed fixed-window rate limiting, readiness checks for connectivity and Alembic head alignment, and production fail-closed behavior.
- [x] Integer-minor-unit ledger amounts and owner-scoped financial records.
- [x] PostgreSQL custom-format backup with SHA-256 sidecar; restore requires explicit destructive confirmation and validates the dump format.
- [x] Restore script now requires the checksum sidecar and verifies it before invoking pg_restore.
- [x] Migration regression now asserts owner foreign keys across all private owner-bearing tables and database uniqueness constraints for activity, ledger and notification idempotency.

### Remaining database engineering work

- [ ] Exact-head CI: pass the full backend suite, SQLite migration suite, PostgreSQL migration integration, frontend/browser suite and live Blender/FFmpeg gate. A previous Blender run failed because Blender-bundled Python lacked NumPy; CI now installs python3-numpy and exposes the distro package path. This dependency fix and the new migration assertions still require a green exact-head run.
- [ ] Migration drift control: add a repeatable Alembic autogenerate/schema-diff gate against ORM metadata, with reviewed exceptions for intentionally migration-only constraints. Ensure CI fails when model metadata and migration head drift.
- [ ] PostgreSQL constraint matrix: extend integration tests to exercise rejected orphan-owner inserts, uniqueness conflicts under concurrent transactions, FK delete behavior, JSON payload round trips, timezone-aware timestamps and transaction rollback—not only schema inspection.
- [x] Ownership nullability policy for core private records: migration 0012 backfills are already handled by the earlier owner-adoption revision, then enforces NOT NULL on conversations, memories and workflows. Shared Resource catalogue rows and nullable audit actors remain nullable by design. [ ] Extend the explicit nullability audit to every future owner-bearing table before adding it to the ORM registry.
- [ ] Database-level tenant defense: assess PostgreSQL row-level security as a second boundary only if application code can reliably set and clear principal context per transaction/connection. Do not enable RLS until pooled-connection leakage, background jobs, migrations and trusted admin paths have dedicated tests.
- [ ] Raw SQL/Core audit: finish a repository-wide inventory of text(), exec_driver_sql, Core table DML, engine connections, direct SessionLocal and background sessions. Every bypass of ORM criteria must be classified as fixed system SQL, migration code, reviewer/admin operation or principal-scoped worker, with a negative test where tenant data is accessible.
- [ ] Concurrency/idempotency: test race conditions for payment verification/refund reservation, notification claims, activity ingestion and upsert paths on PostgreSQL using concurrent transactions. Database unique constraints must be the final arbiter, not only preflight SELECTs.
- [ ] Query/index review: collect representative EXPLAIN (ANALYZE, BUFFERS) plans for Academy/activity timelines, memory retrieval, resource type/owner lookups, notifications due for delivery and ledger reports. Add indexes only when supported by measured plans and include migration cost.
- [ ] Connection management: document supported PostgreSQL major versions, connection pool sizing, pool timeout/recycle/pre-ping behavior, worker-count budget and optional PgBouncer transaction-pooling compatibility. Validate production TLS certificate verification and secret rotation in the actual environment.
- [ ] Retention and deletion: prove retention cleanup is bounded, owner-scoped, restart-safe and transactionally consistent across normalized activity rows and legacy Resource copies; document backup retention and deletion limitations caused by immutable audit/financial records.
- [ ] Backup/restore automation: test backup and restore scripts with a disposable PostgreSQL service, including missing checksum, corrupted dump, wrong database, failed restore and post-restore Alembic/readiness checks. Run an isolated production-like restore drill and record measured RPO/RTO.
- [ ] Operations/observability: add database pool saturation, connection failure, migration lag, slow-query and backup-age monitoring with actionable alerts; define retention and access control for DB logs without recording credentials or user content.
- [ ] Supply-chain hardening: pin/hash backend dependency artifacts and verify migration/runtime tooling versions; current requirements lock is exact-version but artifact hashes remain open.

### Database release gates

Do not mark the database workstream complete until exact-head CI is green, schema-drift and PostgreSQL constraint/concurrency tests are implemented, all tenant-bypass call sites are classified, and a production-like backup/restore drill has passed. Database RLS is an evaluation item, not an assumed requirement for the current single-user product boundary. Cloudflare and Render remain out of scope.
