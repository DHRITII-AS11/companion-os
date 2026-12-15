# WS-01 Phase 8 — Authoritative state integration

The renderer is a consumer of the shared Companion state stream. It does not create task
state, infer task progress, or own the task lifecycle. Intelligence remains authoritative
for task-scoped state; the renderer maps accepted state to avatar expression, gesture and
the Phase 7 holographic intensity.

## Delta contract

Listen for `companion:state.v1` with a version-1 envelope containing `event_id`,
UTC `occurred_at`, `source`, and `state`. Intelligence events must include
`task_id`, positive `sequence`, and positive `status_version`. Per-task deltas
must be contiguous and status versions cannot regress. Duplicate IDs, stale sequence
numbers, invalid timestamps, and unscoped intelligence events are ignored.

## Gap reconciliation

When a task delta skips a sequence, the renderer holds its last accepted projection and
emits `companion:state.reconcile.v1` with `request_id`, `task_id`,
`after_sequence`, and `requested_sequence`. The owning intelligence/state integration
may answer with `companion:state.snapshot.v1`. A snapshot carries the normal state
envelope plus the same `request_id`, `task_id`, `sequence`, and `status_version`.
Only a matching outstanding request can bridge the gap; snapshots must cover the
requested sequence and cannot regress the task cursor or status version. Late deltas
and stale snapshots remain rejected.

The renderer retains independent cursors per task, bounds cursor/event history, and
exposes `data-state-projection`, task ID, sequence and status-version diagnostics.
The integration boundary is event-based so Chat 03 / the intelligence workstream
continues to own task state and reconciliation data. This phase does not add a second
state store or backend task API.
