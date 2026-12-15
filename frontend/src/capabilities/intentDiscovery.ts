import type { CapabilityCardModel } from "./types";

/**
 * Exact output shape emitted by Chat 03's intent_classification model purpose.
 * This is a consumer-side projection, not a new wire endpoint or classifier.
 */
export type Chat03IntentClassification = {
  intent: string;
  confidence: number;
  entities: string[];
};

export const INTENT_DISCOVERY_MIN_CONFIDENCE = 0.6;

function normalizeIntent(value: string): string {
  return value.trim().toLocaleLowerCase().replace(/\\s+/g, " ");
}

/**
 * Validate the bounded Chat 03 output before it can influence presentation.
 * No intent is inferred locally and entity strings are deliberately not used.
 */
export function normalizeChat03IntentClassification(
  value: unknown,
): Chat03IntentClassification | null {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  const candidate = value as Record<string, unknown>;
  if (
    Object.keys(candidate).length !== 3 ||
    !Object.prototype.hasOwnProperty.call(candidate, "intent") ||
    !Object.prototype.hasOwnProperty.call(candidate, "confidence") ||
    !Object.prototype.hasOwnProperty.call(candidate, "entities")
  ) return null;

  const { intent, confidence, entities } = candidate;
  if (
    typeof intent !== "string" || intent.trim().length < 1 || intent.length > 80 ||
    typeof confidence !== "number" || !Number.isFinite(confidence) ||
    confidence < 0 || confidence > 1 ||
    !Array.isArray(entities) || entities.length > 12 ||
    entities.some((entity) => typeof entity !== "string" || entity.length > 80)
  ) return null;

  return { intent: intent.trim(), confidence, entities: [...entities] as string[] };
}

/**
 * Stable presentation-only ranking. Matching intent hints move to the front;
 * every input card remains present and original order is retained within groups.
 * Invalid/low-confidence signals produce the neutral input order.
 */
export function applyIntentDiscoveryOrder(
  capabilities: readonly CapabilityCardModel[],
  classification: unknown,
): CapabilityCardModel[] {
  const normalized = normalizeChat03IntentClassification(classification);
  if (!normalized || normalized.confidence < INTENT_DISCOVERY_MIN_CONFIDENCE) {
    return [...capabilities];
  }

  const intent = normalizeIntent(normalized.intent);
  if (!intent) return [...capabilities];

  const matching: CapabilityCardModel[] = [];
  const remaining: CapabilityCardModel[] = [];
  for (const capability of capabilities) {
    const matches = capability.intentHints.some(
      (hint) => normalizeIntent(hint) === intent,
    );
    (matches ? matching : remaining).push(capability);
  }
  return [...matching, ...remaining];
}

/** True only when a valid, sufficiently confident signal matches a visible card. */
export function hasIntentDiscoveryMatch(
  capabilities: readonly CapabilityCardModel[],
  classification: unknown,
): boolean {
  const normalized = normalizeChat03IntentClassification(classification);
  if (!normalized || normalized.confidence < INTENT_DISCOVERY_MIN_CONFIDENCE) return false;
  const intent = normalizeIntent(normalized.intent);
  return Boolean(intent) && capabilities.some((capability) =>
    capability.intentHints.some((hint) => normalizeIntent(hint) === intent),
  );
}
