# Daily OS behavioural data lifecycle

## Scope and operating mode

Daily OS behavioural evidence is optional. Collection is disabled unless the authenticated principal explicitly opts in through `PUT /api/v1/daily-os/consent`. Signed HMAC bearer tokens resolve to active `UserIdentity` records. Daily OS profiles, goals, recommendations, schedules, normalized events, consent and consent history are scoped by the authenticated `owner_id`. The legacy installation is mapped to the `local` principal; unowned legacy Daily OS Resource rows are backfilled to `local`.

## Data collected

The normalized `daily_activity_events` table stores compact learning signals:

- source, activity type, action and outcome;
- bounded skill tags;
- optional duration and 0–100 score;
- difficulty and an optional domain evidence reference;
- occurrence/recording timestamps, schema version and optional idempotency key.

Do not store source code, chat transcripts, lesson bodies, quiz answers, reflections, credentials, document contents or generated artifact contents in activity events. A domain reference must be a stable non-content identifier, not a URL or secret-bearing payload.

Participation is not competency. Time, clicks, lesson completion and activity counts are participation signals. Skill competency requires repeated, scored assessment evidence and must retain provenance and uncertainty.

## Consent lifecycle

- No consent row means analytics are disabled.
- The migration creates no opt-in record; the effective default is disabled.
- The consent API exposes the current state and requires explicit opt-in.
- Consent transitions are appended to `daily_activity_consent_history`, which stores only enabled state, retention period, policy version and timestamp.
- Revocation immediately blocks new event writes and hides behavioural activity/learner-state reads. Revocation does not itself erase historical events; use the deletion endpoint for erasure.
- Consent history is an audit record and is not included in behavioural analytics.

Retention is configurable from 30 to 3,650 days, with a 365-day default. Changing retention affects future cleanup; it does not immediately erase data until the cleanup job runs.

## Retention

The scheduler runs the cleanup once per UTC calendar day per running process. Normalized events are deleted using an indexed set-based SQL delete on `occurred_at`. Legacy Resource-backed events are scanned during the transition because their timestamps live in JSON payloads. Legacy rows with missing or invalid timestamps are deleted rather than retained indefinitely.

The cleanup function can also be invoked directly by maintenance code. It commits its own deletion transaction and returns normalized/legacy deletion counts. The scheduler's daily gate is process-local; after a restart, cleanup may run again that day. Repeated cleanup is idempotent.

## Export

`GET /api/v1/daily-os/export` returns the authenticated principal's learner profile, learner-authored goals, current consent/retention preference and up to 100 normalized/legacy activity events from the most recent 30 days when consent is enabled. When consent is disabled, the export includes an empty activity list. The response includes scope and limitation metadata. It excludes chat transcripts, credentials, source code, lesson content and model training rows; it is not a full account/database export.

## Deletion

`DELETE /api/v1/daily-os/activity` deletes only the authenticated principal's normalized activity events, legacy activity-event resources, persisted Daily OS recommendations and adaptive schedules, then disables that principal's consent and appends a consent-history entry. Repeating the request is safe. Deletion is committed in one database transaction; callers should treat a failed response as unsuccessful and retry after resolving the database error.

The endpoint currently does not delete the learner profile or declared goals because those are user-authored planning records, not derived behavioural evidence. The per-principal assessment model is deleted with activity evidence. Any future cached learner-state snapshots, skill-evidence projections, personalization features or event outbox rows must be added to the deletion scope before they are introduced.

## Legacy transition and migrations

Alembic revisions are expected to run in order:

1. `0001_initial_schema` — base application schema.
2. `0002_daily_activity_events` — normalized event table and legacy Resource event backfill.
3. `0003_daily_activity_privacy` — consent and consent-history tables.
4. `0004_user_identity_registry` — stable internal principal registry, seeded with the legacy `local` principal.\n5. `0005_daily_os_user_ownership` — per-principal event/consent ownership, principal-scoped idempotency, and legacy `local` backfill.

The normalized reader temporarily merges normalized events with legacy Resource-backed events. New writes target the normalized table. Remove legacy reads and JSON scans only after migration/backfill integrity has been verified on supported deployments and no legacy event rows remain.

## Known release gates

- Daily OS data ownership and API-level isolation are implemented for the Daily OS endpoints; source-domain records in other platform modules still require a separate comprehensive ownership audit before declaring the entire platform multi-tenant safe.
- The legacy event backfill skips rows without parseable occurrence timestamps and does not currently attach a legacy-row idempotency key.
- Source instrumentation covers Academy lesson completion, Engineering Arena submissions, Knowledge Library quiz submissions, Project Forge artifact creation, Creator Studio draft creation/revisions/editorial transitions, mission creation/completion and explicit focus-session start/completion signals. Additional start, abandonment and revision events should be added as remaining platform workflows are connected.
- Domain-level event writes must remain in the same transaction as their source action. Review any source workflow that commits internally before adding instrumentation.
- Validate migrations against both a fresh database and a populated legacy database for every supported database dialect before production rollout.
- The consent-gated Daily OS assessment baseline may train only from per-principal scored pass/fail metadata after the minimum sample and class-balance checks pass. Model coefficients, event-ID lineage and holdout metrics are stored per principal; activity deletion removes the trained model. See `docs/DAILY_OS_ML.md`. Do not export behavioural training data or use model output for certification or other high-impact decisions.


## Identity foundation status

Migration `0004_user_identity_registry` introduces stable internal principal identifiers and preserves the existing installation as the explicit `local` principal. This is a schema foundation only: it does not yet authenticate additional users, scope Daily OS rows, or make the application multi-user safe. Shared-token local mode remains single-user until signed principal authentication, ownership columns, per-user consent, route-level scoping, and cross-user isolation tests are implemented together.
