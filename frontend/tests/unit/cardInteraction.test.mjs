import test from "node:test";
import assert from "node:assert/strict";
import { capabilityCardReaction, normalizeCapabilityCardInteraction } from "../../src/components/cardInteraction.mjs";

const interaction = (overrides = {}) => ({
  version: 1,
  event_id: "card-event-1",
  occurred_at: "2026-12-15T10:00:00.000Z",
  action: "hover",
  capability_id: "capability.calendar",
  ...overrides,
});

test("normalizes a valid card interaction without mutating its source", () => {
  const source = interaction({ correlation_id: "task-correlation-1" });
  const before = structuredClone(source);
  assert.deepEqual(normalizeCapabilityCardInteraction(source), source);
  assert.deepEqual(source, before);
});

test("rejects unsupported versions, malformed IDs, invalid timestamps and unknown actions", () => {
  for (const value of [
    interaction({ version: 2 }),
    interaction({ event_id: "" }),
    interaction({ event_id: "x".repeat(129) }),
    interaction({ occurred_at: "2026-12-15T10:00:00+05:30" }),
    interaction({ occurred_at: "2026-02-30T10:00:00.000Z" }),
    interaction({ action: "execute" }),
    interaction({ capability_id: "../private" }),
    interaction({ capability_id: " " }),
    interaction({ correlation_id: "x".repeat(129) })
  ]) assert.equal(normalizeCapabilityCardInteraction(value), null);
});

test("maps hover and keyboard focus to a pointing reaction, selection to present", () => {
  assert.deepEqual(capabilityCardReaction("hover"), {
    interaction: "hover", emotion: "curious", gesture: "point", holographicIntensity: 0.3
  });
  assert.deepEqual(capabilityCardReaction("focus"), {
    interaction: "focus", emotion: "curious", gesture: "point", holographicIntensity: 0.3
  });
  assert.deepEqual(capabilityCardReaction("select"), {
    interaction: "selected", emotion: "happy", gesture: "present", holographicIntensity: 0.38
  });
});

test("unknown actions resolve to a safe neutral presentation", () => {
  assert.deepEqual(capabilityCardReaction("execute"), {
    interaction: "idle", emotion: "neutral", gesture: "idle", holographicIntensity: 0.18
  });
});
