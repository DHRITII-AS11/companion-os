# Workstream 5 — Business, Analytics & Proactive Intelligence

**Implementation branch:** `import/companion-os-source`  
**Scope:** Six connected concepts covering platform integrations, billing, business intelligence, personal analytics, proactive assistance, and consent/privacy/data rights.  
**Product boundary:** Companion OS remains a local-first personal operating environment. External providers are credential-gated; this document does not claim live merchant/provider approval or production deployment.

## 5.1 Platform Integrations

Implemented:
- OAuth connection/status/callback/disconnect flows for supported GitHub, Google/YouTube, LinkedIn and Meta integrations.
- Signed, expiring, one-time OAuth state; encrypted token storage; local credential removal and reconnect state.
- Explicit confirmation and editorial readiness gates for creator publishing.
- Razorpay order, subscription, cancellation, refund, signature verification and signed webhook reconciliation.
- Provider identifiers and event keys are used to prevent duplicate financial side effects.

Verification:
- OAuth state replay rejection, missing-credential behavior, token encryption/disconnect and mocked LinkedIn/YouTube/Meta publishing are covered by integration tests.
- Razorpay signature/webhook and recurring charge reconciliation are covered by backend tests.

External gate:
- Real OAuth app review, merchant credentials, provider scopes, webhook delivery and private/test-account publication must be verified by the operator.

## 5.2 Monetization & Billing

Implemented:
- Owner-scoped business ledger using integer minor units (INR amounts in paise).
- Manual income/expense records with idempotency keys.
- Currency-separated summaries; currencies are never aggregated together.
- Draft → issued → paid/void invoice transitions; paid invoices post income exactly once.
- Subscription lifecycle, payment/refund reconciliation and recurring-charge ledger posting.
- Subscription usage entitlements for workspaces, monthly tasks and creator drafts, enforced before matching resource creation.
- Billing UI for subscriptions, orders/refunds, ledger, invoices, financial summaries and quotas.

Verification:
- Ledger idempotency, currency-safe totals, invoice transition guards, exactly-once posting, recurring payment reconciliation and usage quota enforcement are covered in `backend/tests/test_phases_11_14.py`.

Boundary:
- Internal management ledger and invoice lifecycle are not statutory accounting, tax compliance or certified invoicing software. Live payments require Razorpay test-mode validation before production.

## 5.3 Business Intelligence

Implemented:
- Financial summaries by currency and month, expense categories, refunds, net position and recurring subscription income.
- Usage snapshots with active-plan limits and remaining/exceeded calculations.
- Financial and usage data are sourced from persisted owner-scoped records, not UI-only counters.
- Billing surface exposes these summaries with explicit internal-ledger disclaimer.

Verification:
- Backend tests assert integer minor-unit arithmetic, currency separation, recurring income reconciliation and plan usage enforcement.

## 5.4 Personal Analytics & Growth

Implemented:
- 7–365 day evidence analytics, active days, streaks, trend, focus time, source breakdown and scored skill evidence.
- Behavioural metrics are hidden when explicit analytics consent is disabled.
- Future-dated events are excluded; event counts and focus duration are not represented as mastery.
- Growth UI combines dated activity trends with evidence-based skill summaries and low-evidence messaging.

Verification:
- Consent-aware analytics and evidence aggregation are covered by `test_phases_11_14.py`; consent lifecycle, retention and deletion are covered by `test_daily_os_privacy.py`.

## 5.5 Proactive Intelligence

Implemented:
- Persistent principal-scoped in-app notifications with unique owner/event keys.
- Scheduled notifications, due reminder materialization, delivery, read state and snooze.
- Idempotent reminder materialization and due-delivery processing across retries.
- Explicit principal context during scheduler processing; malformed reminder dates are skipped and logged.
- Header notification centre with refresh, unread count, read and snooze controls.
- Deadline-based goal nudges are materialized once.

Verification:
- Scheduler idempotency, owner scoping, scheduled-state transitions, read/snooze guards and single goal-nudge creation are covered by `test_phases_11_14.py`.

Boundary:
- Durable in-app notifications are implemented. Email, SMS and push delivery are not claimed.

## 5.6 Consent, Privacy & Data Rights

Implemented:
- Behavioural collection is off by default and requires explicit principal consent.
- Consent changes are audited with policy version and retention period.
- Collection is blocked after revocation; retention cleanup is owner-scoped.
- Activity erasure deletes normalized and legacy behavioural events plus derived recommendations, schedules and trained learner models, then disables collection.
- Daily OS exposes an explicit consent toggle, retention-period selection (30–3,650 days), a principal-scoped learner-data JSON export, and a destructive activity-erasure action with confirmation.
- `GET /api/v1/daily-os/export` returns the authenticated learner's profile, goals, consent and up to 100 activity events from the latest 30 days when consent is enabled; the response states its scope and exclusions. It is not a full account export.
- Export is intentionally scoped and labelled: current learner profile, goals, consent and up to 100 activity events from the latest 30 days. It is not represented as a full database/account export.
- Chat transcripts, source code and lesson content are excluded from behavioural evidence collection.

Verification:
- Default-off consent, opt-in/out history, collection blocking, deletion idempotency, derived-record deletion, retention cutoffs and owner boundaries are covered by `backend/tests/test_daily_os_privacy.py`.
- UI controls are part of the Daily OS surface and use the existing consent and erasure APIs.

## Stage 5 reliability hardening

The Stage 5 repair branch adds two database-level safeguards to existing workflows:

- Manual ledger idempotency keys now represent one immutable request. Replaying the same payload returns the original entry; reusing the key with a different amount, currency, type, category, description or explicitly supplied occurrence time returns HTTP 409. This prevents a client retry or key collision from being silently reported as a successful replay of different financial data.
- Scheduled notification delivery now uses a conditional database update (scheduled → delivered) scoped to the notification owner and due time. Concurrent scheduler instances that selected the same stale candidate cannot both claim it or increment its delivery-attempt counter.

Regression tests cover conflicting ledger-key reuse, two stale scheduler workers competing for one due notification, and cross-principal isolation for business ledger entries, invoices, notifications and consented analytics. A browser acceptance test also exercises consent opt-in/out, retention updates, JSON export and confirmed erasure; the billing browser test covers ledger entry creation and invoice draft → issued → paid. These tests verify repository-level ownership and atomicity contracts; they do not replace a live multi-instance deployment drill or Razorpay test-account lifecycle verification.

## Regression and build commands

```bash
cd backend
PYTHONPATH=. python -m pytest -q
python -m compileall -q app
```

```bash
cd frontend
npm ci
npm run build
```

The GitHub Actions run for the final Workstream 5 commit must pass the complete backend suite, migration checks, PostgreSQL integration, frontend production build and live Docker checks configured by the repository workflow before this workstream is marked CI-verified.

## Acceptance boundary and completion decision

The six application concepts are connected to persisted workflows, API validation, principal ownership, UI controls and automated regression coverage. The privacy pass closes the previously missing user-facing retention/export/erasure controls. Predictive growth forecasts are disabled in the analytics API and UI until longitudinal validation supports them; descriptive activity history and evidence-backed skill summaries remain available.

Do not infer that a passing CI run completes live provider, billing or production acceptance. Still required before deployment: Razorpay test-mode lifecycle verification; real OAuth provider tests; browser accessibility/responsive checks; scheduler restart/retry validation on the target topology; PostgreSQL production backup/restore drill; monitoring/alerting; and independent security/privacy review.
