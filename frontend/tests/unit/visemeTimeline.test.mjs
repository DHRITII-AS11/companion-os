import test from "node:test";
import assert from "node:assert/strict";
import { normalizeVisemeCues, visemeAtTime } from "../../src/components/visemeTimeline.mjs";

test("normalizes valid cues into stable chronological order", () => {
  const cues = normalizeVisemeCues([
    { atMs: 80, durationMs: 60, viseme: "ee" },
    { atMs: 0, durationMs: 80, viseme: "aa" },
    { atMs: 80, durationMs: 40, viseme: "oh" },
  ]);
  assert.deepEqual(cues.map(cue => cue.viseme), ["aa", "ee", "oh"]);
  assert.equal(visemeAtTime(cues, 80)?.viseme, "oh");
});

test("drops malformed cues and bounds count, duration and timeline", () => {
  const cues = normalizeVisemeCues([
    null,
    { atMs: -1, durationMs: 10, viseme: "aa" },
    { atMs: 1, durationMs: 0, viseme: "aa" },
    { atMs: 2, durationMs: 10001, viseme: "ee" },
    { atMs: 600001, durationMs: 10, viseme: "oh" },
    { atMs: 3, durationMs: 10, viseme: "not-a-viseme" },
    { atMs: 4, durationMs: 10, viseme: "fv" },
  ], { maxCues: 20 });
  assert.deepEqual(cues, [{ atMs: 4, durationMs: 10, viseme: "fv" }]);
  assert.equal(normalizeVisemeCues([
    { atMs: 0, viseme: "aa" }, { atMs: 1, viseme: "ee" }
  ], { maxCues: 1 }).length, 1);
});

test("resolves gaps, overlaps, seeking and expired cues deterministically", () => {
  const cues = normalizeVisemeCues([
    { atMs: 100, durationMs: 100, viseme: "aa" },
    { atMs: 150, durationMs: 20, viseme: "fv" },
    { atMs: 300, viseme: "mbp" },
  ]);
  assert.equal(visemeAtTime(cues, 99), null);
  assert.equal(visemeAtTime(cues, 120)?.viseme, "aa");
  assert.equal(visemeAtTime(cues, 160)?.viseme, "fv");
  assert.equal(visemeAtTime(cues, 171), null);
  assert.equal(visemeAtTime(cues, 500)?.viseme, "mbp");
  assert.equal(visemeAtTime(cues, -1), null);
  assert.equal(visemeAtTime(cues, Number.NaN), null);
});

test("does not mutate caller-owned cue arrays", () => {
  const input = [{ atMs: 20, viseme: "ee" }, { atMs: 10, viseme: "aa" }];
  const before = input.map(cue => ({ ...cue }));
  normalizeVisemeCues(input);
  assert.deepEqual(input, before);
});
