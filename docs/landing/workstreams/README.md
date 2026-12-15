# Workstream status register

Each producer owner maintains its own record. Chat 00 may record observed repository metadata, but must not infer implementation completion or acceptance from PR descriptions.

## Current backfill disposition — 2026-12-15

The historic snapshot in `PROJECT_STATUS.md` is intentionally retained as historical evidence, not represented as a live status refresh. Recent repository activity shows work continuing beyond the original Phase 1–6 snapshots (for example, WS-01 PRs #70, #72, #76 and #95; WS-03 PR #44; WS-07 PR #94). Those PR descriptions are not a substitute for fetching every current head and exact-head workflow run.

| Workstream | Owner | Current record disposition | Required backfill evidence |
|---|---|---|---|
| WS-01 | Chat 01 | REFRESH REQUIRED | Current PR stack, exact head, GLB/browser CI, physical device and visual/performance evidence |
| WS-02 | Chat 02 | REFRESH REQUIRED | Current UI stack, ancestry/base, browser/accessibility CI and integration status |
| WS-03 | Chat 03 | REFRESH REQUIRED | Current head, backend CI, router/runtime bindings, PostgreSQL concurrency and security evidence |
| WS-04 | Chat 04 | REFRESH REQUIRED | Current head, audio/transcript CI, interruption and physical-device evidence |
| WS-05 | Chat 05 | REFRESH REQUIRED | Current head, policy projection, authorization and integrated card evidence |
| WS-06 | Chat 06 | REFRESH REQUIRED | Current head, guest A0, principal separation, quota concurrency and lifecycle evidence |
| WS-07 | Chat 07 | REFRESH REQUIRED | Current integrated candidate SHA, contract/security/E2E suite and evidence-manifest run |

## Backfill protocol
1. Fetch each active PR and exact head SHA; record all stacked PRs and base refs.
2. Fetch workflow runs for that exact SHA, distinguishing push and pull_request events.
3. Fetch job conclusions; a run that is queued, cancelled, stale or missing is NOT VERIFIED.
4. Record test commands, changed paths, ownership boundaries and open blockers.
5. Do not modify producer-owned files or upgrade ACCEPTED/DEPLOYED without evidence.
6. Append a dated refresh section; do not overwrite historical snapshots.
