const ACTIONS = new Set(["hover", "focus", "select"]);
const CARD_ID = /^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/;
const UTC_TIMESTAMP = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{3}))?Z$/;

function isUtcTimestamp(value) {
  if (typeof value !== "string") return false;
  const match = UTC_TIMESTAMP.exec(value);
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

/** Strict renderer-side projection of a read-only capability-card interaction. */
export function normalizeCapabilityCardInteraction(value) {
  if (!value || typeof value !== "object" || value.version !== 1 ||
    typeof value.event_id !== "string" || value.event_id.length === 0 || value.event_id.length > 128 ||
    !isUtcTimestamp(value.occurred_at) || !ACTIONS.has(value.action) ||
    typeof value.capability_id !== "string" || !CARD_ID.test(value.capability_id) ||
    (value.correlation_id !== undefined &&
      (typeof value.correlation_id !== "string" || value.correlation_id.length === 0 || value.correlation_id.length > 128))) {
    return null;
  }
  return {
    version: 1,
    event_id: value.event_id,
    occurred_at: value.occurred_at,
    action: value.action,
    capability_id: value.capability_id,
    ...(value.correlation_id ? { correlation_id: value.correlation_id } : {})
  };
}

export function capabilityCardReaction(action) {
  switch (action) {
    case "hover":
      return { interaction: "hover", emotion: "curious", gesture: "point", holographicIntensity: 0.3 };
    case "focus":
      return { interaction: "focus", emotion: "curious", gesture: "point", holographicIntensity: 0.3 };
    case "select":
      return { interaction: "selected", emotion: "happy", gesture: "present", holographicIntensity: 0.38 };
    default:
      return { interaction: "idle", emotion: "neutral", gesture: "idle", holographicIntensity: 0.18 };
  }
}
