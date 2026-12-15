import test from "node:test";
import assert from "node:assert/strict";
import { cappedPixelRatio, shouldRenderFrame } from "../../src/components/rendererPerformance.mjs";

test("caps device pixel ratio to bound drawing-buffer cost", () => {
  assert.equal(cappedPixelRatio(3), 1.5);
  assert.equal(cappedPixelRatio(1), 1);
  assert.equal(cappedPixelRatio(0), 1);
  assert.equal(cappedPixelRatio(Number.NaN), 1);
  assert.equal(cappedPixelRatio(2, 1.25), 1.25);
});

test("renders only while visible and intersecting the viewport", () => {
  assert.equal(shouldRenderFrame({ documentVisible: true, inViewport: true }), true);
  assert.equal(shouldRenderFrame({ documentVisible: false, inViewport: true }), false);
  assert.equal(shouldRenderFrame({ documentVisible: true, inViewport: false }), false);
  assert.equal(shouldRenderFrame({ documentVisible: true, inViewport: undefined }), false);
});
