const STATES = new Set(["idle", "listening", "planning", "working", "awaiting_approval", "speaking", "degraded", "error"]);
const SOURCES = new Set(["intelligence", "voice", "ui", "system"]);
const EMOTIONS = new Set(["neutral", "friendly", "happy", "sad", "angry", "curious", "confident", "concerned", "surprised", "thinking"]);
const GESTURES = new Set(["idle", "wave", "listen", "think", "explain", "present", "point", "acknowledge", "success"]);
const RFC3339_UTC = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{3}))?Z$/;

function isUtcTimestamp(value) {
  if (typeof value !== "string") return false;
  const match = RFC3339_UTC.exec(value);
  if (!match) return false;
  const [, year, month, day, hour, minute, second, millisecond = "000"] = match;
  const date = new Date(value);
  return Number.isFinite(date.getTime()) &&
    date.getUTCFullYear() === Number(year) &&
    date.getUTCMonth() + 1 === Number(month) &&
    date.getUTCDate() === Number(day) &&
    date.getUTCHours() === Number(hour) &&
    date.getUTCMinutes() === Number(minute) &&
    date.getUTCSeconds() === Number(second) &&
    date.getUTCMilliseconds() === Number(millisecond);
}

function validEnvelope(detail) {
  return Boolean(detail && typeof detail === "object" &&
    detail.version === 1 &&
    typeof detail.event_id === "string" && detail.event_id.length > 0 && detail.event_id.length <= 128 &&
    isUtcTimestamp(detail.occurred_at) &&
    (detail.correlation_id === undefined || (typeof detail.correlation_id === "string" && detail.correlation_id.length <= 128)) &&
    (detail.task_id === undefined || (typeof detail.task_id === "string" && detail.task_id.length > 0 && detail.task_id.length <= 128)) &&
    SOURCES.has(detail.source) && STATES.has(detail.state) &&
    (detail.emotion === undefined || EMOTIONS.has(detail.emotion)) &&
    (detail.gesture === undefined || GESTURES.has(detail.gesture)));
}

function validTaskVersion(detail) {
  return Number.isSafeInteger(detail.sequence) && detail.sequence > 0 &&
    Number.isSafeInteger(detail.status_version) && detail.status_version > 0;
}

/**
 * Per-task authoritative state projection. Deltas must be contiguous; a full
 * snapshot may bridge a gap only when it answers the outstanding reconcile request.
 */
export function createCompanionStateProjector({ maxTasks = 256, maxEvents = 512 } = {}) {
  const cursors = new Map();
  const pending = new Map();
  const seen = new Set();
  let requestCounter = 0;

  const rememberEvent = (eventId) => {
    seen.add(eventId);
    if (seen.size > maxEvents) seen.delete(seen.values().next().value);
  };
  const rememberCursor = (taskId, cursor) => {
    cursors.delete(taskId);
    cursors.set(taskId, cursor);
    if (cursors.size > maxTasks) {
      const oldestTask = cursors.keys().next().value;
      cursors.delete(oldestTask);
      pending.delete(oldestTask);
    }
  };
  const validateCommon = (detail) => {
    if (!validEnvelope(detail) || seen.has(detail.event_id)) return false;
    if (detail.source === "intelligence" && !detail.task_id) return false;
    if (!detail.task_id && (["planning", "working", "awaiting_approval", "degraded", "error"].includes(detail.state) ||
      detail.sequence !== undefined || detail.status_version !== undefined)) return false;
    if (detail.task_id && !validTaskVersion(detail)) return false;
    return true;
  };

  function acceptDelta(detail) {
    if (!validateCommon(detail)) return { status: seen.has(detail?.event_id) ? "duplicate" : "invalid" };
    if (!detail.task_id) {
      rememberEvent(detail.event_id);
      return { status: "accepted", detail, cursor: null };
    }

    const cursor = cursors.get(detail.task_id) ?? { sequence: 0, statusVersion: 0 };
    if (detail.sequence <= cursor.sequence || detail.status_version < cursor.statusVersion) {
      return { status: "stale", cursor };
    }
    if (cursor.sequence !== 0 && detail.sequence !== cursor.sequence + 1) {
      let request = pending.get(detail.task_id);
      if (!request) {
        request = { requestId: `companion-state-reconcile-${++requestCounter}`, requestedSequence: detail.sequence };
      } else {
        request = { ...request, requestedSequence: Math.max(request.requestedSequence, detail.sequence) };
      }
      pending.set(detail.task_id, request);
      rememberEvent(detail.event_id);
      return { status: "gap", afterSequence: cursor.sequence, ...request, taskId: detail.task_id };
    }

    const nextCursor = { sequence: detail.sequence, statusVersion: detail.status_version };
    rememberCursor(detail.task_id, nextCursor);
    const request = pending.get(detail.task_id);
    if (request && detail.sequence >= request.requestedSequence) pending.delete(detail.task_id);
    const reconciling = pending.has(detail.task_id);
    rememberEvent(detail.event_id);
    return { status: "accepted", detail, cursor: nextCursor, reconciling };
  }

  function acceptSnapshot(detail) {
    if (!validateCommon(detail) || !detail.task_id || detail.source !== "intelligence" ||
      typeof detail.request_id !== "string" || detail.request_id.length === 0 || detail.request_id.length > 128) {
      return { status: seen.has(detail?.event_id) ? "duplicate" : "invalid" };
    }
    const request = pending.get(detail.task_id);
    if (!request || request.requestId !== detail.request_id) return { status: "unsolicited-snapshot" };
    const cursor = cursors.get(detail.task_id) ?? { sequence: 0, statusVersion: 0 };
    if (detail.sequence <= cursor.sequence || detail.status_version < cursor.statusVersion ||
      detail.sequence < request.requestedSequence) return { status: "stale-snapshot", cursor };
    const nextCursor = { sequence: detail.sequence, statusVersion: detail.status_version };
    rememberCursor(detail.task_id, nextCursor);
    pending.delete(detail.task_id);
    rememberEvent(detail.event_id);
    return { status: "accepted", detail, cursor: nextCursor, reconciled: true };
  }

  return {
    acceptDelta,
    acceptSnapshot,
    getCursor(taskId) {
      const cursor = cursors.get(taskId);
      return cursor ? { ...cursor } : null;
    },
    getPendingRequest(taskId) {
      const request = pending.get(taskId);
      return request ? { ...request } : null;
    }
  };
}
