/**
 * Deterministic, bounded viseme timeline helpers shared by the renderer and Node tests.
 * Cues are relative to the media element's currentTime, in milliseconds.
 */

/**
 * @typedef {{ atMs: number, durationMs?: number, viseme: "aa"|"ee"|"oh"|"fv"|"mbp"|"rest" }} VisemeCue
 */

/**
 * Validate, bound and stably order cues. Invalid cues are dropped; equal-time cues
 * retain source order, so the last cue at a timestamp deterministically wins.
 * @param {unknown} input
 * @param {{ maxCues?: number, maxTimelineMs?: number, maxDurationMs?: number }} [limits]
 * @returns {VisemeCue[]}
 */
export function normalizeVisemeCues(input, limits = {}) {
  if (!Array.isArray(input)) return [];
  const maxCues = limits.maxCues ?? 4000;
  const maxTimelineMs = limits.maxTimelineMs ?? 600000;
  const maxDurationMs = limits.maxDurationMs ?? 10000;
  const accepted = [];
  input.slice(0, maxCues).forEach((cue, index) => {
    if (!cue || typeof cue !== "object") return;
    const { atMs, durationMs, viseme } = cue;
    if (!Number.isFinite(atMs) || atMs < 0 || atMs > maxTimelineMs) return;
    if (!["aa", "ee", "oh", "fv", "mbp", "rest"].includes(viseme)) return;
    if (durationMs !== undefined &&
      (!Number.isFinite(durationMs) || durationMs <= 0 || durationMs > maxDurationMs)) return;
    accepted.push({ cue: { atMs, ...(durationMs === undefined ? {} : { durationMs }), viseme }, index });
  });
  accepted.sort((a, b) => a.cue.atMs - b.cue.atMs || a.index - b.index);
  return accepted.map(item => item.cue);
}

/**
 * Return the cue active at a media-clock position. A later cue supersedes an
 * overlapping earlier cue. Once the latest cue expires, the rest pose is returned.
 * @param {VisemeCue[]} cues
 * @param {number} timeMs
 * @returns {VisemeCue | null}
 */
export function visemeAtTime(cues, timeMs) {
  if (!Array.isArray(cues) || !cues.length || !Number.isFinite(timeMs) || timeMs < 0) return null;
  let low = 0;
  let high = cues.length - 1;
  let selected = -1;
  while (low <= high) {
    const middle = (low + high) >>> 1;
    if (cues[middle].atMs <= timeMs) {
      selected = middle;
      low = middle + 1;
    } else {
      high = middle - 1;
    }
  }
  if (selected < 0) return null;
  const cue = cues[selected];
  if (cue.durationMs !== undefined && timeMs > cue.atMs + cue.durationMs) return null;
  return cue;
}
