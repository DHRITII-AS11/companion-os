import test from "node:test";
import assert from "node:assert/strict";
import { cappedPixelRatio, shouldRenderFrame } from "../../src/components/rendererPerformance.mjs";

test("pixel ratio stays within the configured GPU drawing-buffer budget", () => {
  const cases = [
    [0.5, 1.5, 0.5],
    [1, 1.5, 1],
    [1.25, 1.5, 1.25],
    [1.5, 1.5, 1.5],
    [2, 1.5, 1.5],
    [3, 1.5, 1.5],
    [8, 1.5, 1.5],
    [4, 1, 1],
    [4, 2, 2],
  ];
  for (const [input, cap, expected] of cases) {
    assert.equal(cappedPixelRatio(input, cap), expected, `DPR ${input} with cap ${cap}`);
  }
});

test("invalid browser DPR and invalid caps resolve to safe defaults", () => {
  for (const input of [0, -1, Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY, undefined, null]) {
    assert.equal(cappedPixelRatio(input), 1);
  }
  for (const cap of [0, -1, Number.NaN, Number.POSITIVE_INFINITY, undefined, null]) {
    assert.equal(cappedPixelRatio(3, cap), 1.5);
  }
});

test("render activity requires both a visible document and an intersecting stage", () => {
  const cases = [
    [{ documentVisible: true, inViewport: true }, true],
    [{ documentVisible: false, inViewport: true }, false],
    [{ documentVisible: true, inViewport: false }, false],
    [{ documentVisible: false, inViewport: false }, false],
    [{ documentVisible: true, inViewport: undefined }, false],
    [{ documentVisible: undefined, inViewport: true }, false],
    [{ documentVisible: 1, inViewport: true }, false],
    [{ documentVisible: true, inViewport: 1 }, false],
    [{}, false],
    [null, false],
  ];
  for (const [state, expected] of cases) {
    if (state === null) {
      assert.throws(() => shouldRenderFrame(state), TypeError);
    } else {
      assert.equal(shouldRenderFrame(state), expected);
    }
  }
});

test("visibility transitions do not change task or audio ownership contracts", () => {
  const visible = { documentVisible: true, inViewport: true };
  const hidden = { documentVisible: false, inViewport: true };
  const offscreen = { documentVisible: true, inViewport: false };
  assert.equal(shouldRenderFrame(visible), true);
  assert.equal(shouldRenderFrame(hidden), false);
  assert.equal(shouldRenderFrame(offscreen), false);
  assert.equal(shouldRenderFrame(visible), true);
});
