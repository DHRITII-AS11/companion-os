/** Small, deterministic renderer-budget helpers shared with unit tests. */
export function cappedPixelRatio(devicePixelRatio, max = 1.5) {
  const ratio = Number.isFinite(devicePixelRatio) && devicePixelRatio > 0 ? devicePixelRatio : 1;
  const cap = Number.isFinite(max) && max > 0 ? max : 1.5;
  return Math.min(ratio, cap);
}

export function shouldRenderFrame({ documentVisible, inViewport }) {
  return documentVisible === true && inViewport === true;
}
