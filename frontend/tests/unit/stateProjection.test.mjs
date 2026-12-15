import test from "node:test";
import assert from "node:assert/strict";
import { createCompanionStateProjector } from "../../src/components/stateProjection.mjs";

const event = (overrides = {}) => ({
  version: 1,
  event_id: "state-event-1",
  occurred_at: "2026-12-15T10:00:00.000Z",
  source: "intelligence",
  task_id: "task-a",
  sequence: 1,
  status_version: 1,
  state: "planning",
  ...overrides,
});

test("accepts contiguous task deltas and rejects duplicate or stale replays", () => {
  const projection = createCompanionStateProjector();
  assert.equal(projection.acceptDelta(event()).status, "accepted");
  assert.equal(projection.acceptDelta(event()).status, "duplicate");
  assert.equal(projection.acceptDelta(event({ event_id: "state-event-old", sequence: 1, status_version: 1, state: "error" })).status, "stale");
  assert.equal(projection.acceptDelta(event({ event_id: "state-event-2", sequence: 2, status_version: 2, state: "working" })).status, "accepted");
  assert.deepEqual(projection.getCursor("task-a"), { sequence: 2, statusVersion: 2 });
});

test("requests one reconciliation for a sequence gap and accepts only its matching snapshot", () => {
  const projection = createCompanionStateProjector();
  projection.acceptDelta(event());
  const gap = projection.acceptDelta(event({ event_id: "state-event-3", sequence: 3, status_version: 3, state: "working" }));
  assert.equal(gap.status, "gap");
  assert.equal(gap.afterSequence, 1);
  assert.equal(gap.requestedSequence, 3);
  assert.equal(projection.acceptDelta(event({ event_id: "state-event-3", sequence: 3, status_version: 3, state: "working" })).status, "duplicate");
  const repeatedGap = projection.acceptDelta(event({ event_id: "state-event-4", sequence: 4, status_version: 4, state: "speaking" }));
  assert.equal(repeatedGap.status, "gap");
  assert.equal(repeatedGap.requestId, gap.requestId);
  assert.equal(repeatedGap.requestedSequence, 4);

  const unsolicited = projection.acceptSnapshot(event({
    event_id: "snapshot-unrequested", sequence: 4, status_version: 4, request_id: "wrong-request"
  }));
  assert.equal(unsolicited.status, "unsolicited-snapshot");

  const snapshot = projection.acceptSnapshot(event({
    event_id: "snapshot-matching", sequence: 4, status_version: 4, state: "speaking", request_id: gap.requestId
  }));
  assert.equal(snapshot.status, "accepted");
  assert.equal(snapshot.reconciled, true);
  assert.deepEqual(projection.getCursor("task-a"), { sequence: 4, statusVersion: 4 });
  assert.equal(projection.getPendingRequest("task-a"), null);
  assert.equal(projection.acceptDelta(event({ event_id: "late-gap-replay", sequence: 3, status_version: 3 })).status, "stale");
});

test("rejects snapshots that cannot cover the gap or regress status versions", () => {
  const projection = createCompanionStateProjector();
  projection.acceptDelta(event());
  const gap = projection.acceptDelta(event({ event_id: "state-event-3", sequence: 3, status_version: 3 }));
  assert.equal(projection.acceptSnapshot(event({
    event_id: "snapshot-too-old", sequence: 2, status_version: 2, request_id: gap.requestId
  })).status, "stale-snapshot");
  assert.equal(projection.acceptSnapshot(event({
    event_id: "snapshot-version-regression", sequence: 3, status_version: 0, request_id: gap.requestId
  })).status, "invalid");
  assert.equal(projection.getPendingRequest("task-a").requestId, gap.requestId);
});

test("keeps task cursors independent and clears a pending gap when deltas catch up", () => {
  const projection = createCompanionStateProjector();
  projection.acceptDelta(event());
  const gap = projection.acceptDelta(event({ event_id: "state-event-3", sequence: 3, status_version: 3 }));
  assert.equal(gap.status, "gap");
  assert.equal(projection.acceptDelta(event({ event_id: "task-b-event-1", task_id: "task-b", sequence: 1, status_version: 1 })).status, "accepted");
  const recoveredDelta = projection.acceptDelta(event({ event_id: "state-event-2", sequence: 2, status_version: 2 }));
  assert.equal(recoveredDelta.status, "accepted");
  assert.equal(recoveredDelta.reconciling, true);
  assert.equal(projection.getPendingRequest("task-a").requestId, gap.requestId);
  const caughtUpDelta = projection.acceptDelta(event({ event_id: "state-event-3-replayed", sequence: 3, status_version: 3 }));
  assert.equal(caughtUpDelta.status, "accepted");
  assert.equal(caughtUpDelta.reconciling, false);
  assert.equal(projection.getPendingRequest("task-a"), null);
});

test("rejects malformed timestamps, unscoped intelligence and non-task error states", () => {
  const projection = createCompanionStateProjector();
  assert.equal(projection.acceptDelta(event({ event_id: "bad-time", occurred_at: "2026-12-15T10:00:00+05:30" })).status, "invalid");
  assert.equal(projection.acceptDelta(event({ event_id: "unscoped", task_id: undefined, sequence: undefined, status_version: undefined })).status, "invalid");
  assert.equal(projection.acceptDelta(event({ event_id: "unscoped-error", source: "ui", task_id: undefined, sequence: undefined, status_version: undefined, state: "error" })).status, "invalid");
});

test("bounds task cursor and event de-duplication memory", () => {
  const projection = createCompanionStateProjector({ maxTasks: 2, maxEvents: 2 });
  projection.acceptDelta(event());
  projection.acceptDelta(event({ event_id: "task-b", task_id: "task-b" }));
  projection.acceptDelta(event({ event_id: "task-c", task_id: "task-c" }));
  assert.equal(projection.getCursor("task-a"), null);
  assert.deepEqual(projection.getCursor("task-c"), { sequence: 1, statusVersion: 1 });
});
