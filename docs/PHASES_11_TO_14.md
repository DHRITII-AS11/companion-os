# Companion OS — Phases 11–14

This delivery completes the application-side implementation for the remaining four phases of the 14-phase roadmap. It builds on the shared-principal database and security foundation, Daily OS evidence pipeline, and existing Razorpay/OAuth integrations.

## Phase 11 — Monetization & Business Intelligence

### Delivered
- Owner-scoped business ledger with integer minor-unit amounts and 64-bit storage.
- Manual income and expense records with per-principal idempotency keys.
- Financial summary by currency, month and expense category. Different currencies are never added together.
- Invoice draft → issued → paid/void lifecycle. A paid invoice posts income to the ledger exactly once.
- Captured Razorpay payments and processed refunds reconcile into the ledger using provider identifiers as idempotency keys.
- Existing Razorpay subscription, cancellation, refund and signed webhook workflows remain credential-gated.
- Per-subscription usage limits can be configured for total workspaces, monthly tasks and monthly creator drafts. Quotas are reported in Billing and enforced before new workspace/task/draft creation when the matching subscription is active.
- Subscription activation and charge webhooks update lifecycle state and reconcile recurring charges into the ledger idempotently.
- Billing UI now includes financial overview, manual ledger, invoice lifecycle, subscriptions, orders and refunds.

### API
- `GET/POST /api/v1/business/ledger`
- `GET /api/v1/business/summary`
- `GET/POST /api/v1/business/invoices`
- `POST /api/v1/business/invoices/{id}/transition`
- `GET /api/v1/business/usage`
- `PUT /api/v1/business/subscriptions/{subscription_id}/usage-limits`
- Existing `/api/v1/payments/razorpay/*` routes

Amounts are stored in paise for INR. This is an internal management ledger and invoice workflow, not a statutory accounting, tax-compliance or invoicing certification. Live payment processing requires merchant credentials and provider webhook configuration.

## Phase 12 — Analytics & Personal Growth

### Delivered
- 7–365 day personal analytics from normalized activity evidence, not page views.
- Consent-aware evidence totals, active days, current streak, period-over-period trend, source breakdown, scored skill evidence and completed focus time.
- Owned goal progress and mission execution summaries.
- Future-dated evidence is excluded. Skill scores are derived only from scored assessment records; event counts are not treated as mastery.
- Growth UI now combines the existing descriptive 14-day trend with 90-day personal evidence and skill metrics.

### API
- `GET /api/v1/analytics/personal?days=90`
- Existing `GET /api/v1/analytics/growth`

Behavioural metrics remain unavailable when the principal has not enabled analytics consent. Goal records remain available independently.

## Phase 13 — Proactive Intelligence

### Delivered
- Persistent, tenant-scoped in-app notifications with unique owner/event keys.
- Explicitly scheduled notifications, reminder materialization, due-time delivery, read state and snooze.
- Scheduler processing is performed in an explicit principal context. Reminder materialization is idempotent across retries and concurrent workers.
- Malformed reminder dates are skipped and logged rather than crashing the scheduler.
- A notification centre appears in the application header and refreshes periodically.

### API
- `GET /api/v1/proactive/notifications`
- `POST /api/v1/proactive/notifications`
- `POST /api/v1/proactive/notifications/{id}/read`
- `POST /api/v1/proactive/notifications/{id}/snooze`
- `GET /api/v1/proactive/summary`
- Unfinished goals with an explicit deadline receive a single idempotent in-app nudge 24 hours before the deadline.

Delivery is durable in-app delivery. Email, SMS, push providers and guaranteed external delivery are not claimed or enabled by this implementation.

## Phase 14 — Security, Reliability & Quality

### Delivered
- Database-backed fixed-window rate limiting in production, shared across application workers. Local development retains the in-process limiter.
- Production fails closed with HTTP 503 if the shared database rate limiter cannot operate.
- Minimal mutation audit events: principal, request ID, HTTP method, route, response status and hashed client fingerprint. Request bodies and credentials are never stored.
- Owner-scoped audit inspection endpoint and Settings UI.
- Principal token versioning and authenticated logout. Logout revokes all previously issued principal tokens for that identity.
- Shared database-backed fixed-window request limiting, with fail-closed behavior when the production database is unavailable.
- Strict validation of token version claims and request correlation IDs.
- CORS permits the frontend's `X-Request-ID` header.
- Security headers are applied to normal and early middleware responses.
- Liveness `/health` and readiness `/ready`; readiness verifies database connectivity and that Alembic is at the repository's current migration head.
- Production configuration now requires the proactive scheduler to be enabled.

### API
- `GET /api/v1/security/audit`
- `GET /api/v1/security/readiness`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/tokens/rotate` (master credential required)
- `GET /ready`

### Migration
- Alembic revision `0011_business_proactive_security` adds the business ledger, notification store, security audit store, shared rate-limit buckets and principal token-version column.
- Fresh install, legacy upgrade and downgrade paths are covered by the migration integration suite.

## Verification boundary

The CI pipeline runs backend compilation, operational script syntax checks, live Python/C/JavaScript Docker sandbox tests, the complete backend suite, SQLite migration tests, PostgreSQL migration integration and the frontend production build. The latest successful run reported 237 backend tests passed (3 live-only tests skipped in the general suite), 3 live Docker tests passed, 5 SQLite migration tests passed, PostgreSQL migration integration passed and frontend build passed. A passing CI run verifies repository code and migration behavior; it does not substitute for target-machine validation, provider credentials, backup restoration drill, external penetration test or legal/accounting review.

## Operational dependencies still owned by the deployer

Before public production traffic:
1. Configure strong distinct API and principal-token secrets, HTTPS origins/hosts, PostgreSQL TLS, payment/OAuth credentials and the scheduler.
2. Configure the database backup destination and run a restore drill using `docs/PRODUCTION_OPERATIONS.md`.
3. Verify proxy client-IP handling and rate-limit behavior in the actual deployment topology.
4. Configure monitoring/alert delivery and review the audit log retention policy.
5. Complete an independent penetration test and review data-retention, privacy, payment, invoice and tax obligations for the target jurisdiction.

These are deployment and governance activities; the repository does not claim that external infrastructure has already been provisioned or tested.
