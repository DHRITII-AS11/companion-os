import type {
  CapabilityCardModel,
  CapabilityCatalogueResult,
  CapabilityRiskTier,
} from "./types";
import { normalizeCapability } from "./normalizeCapability";

export type LandingActorAudience = "guest" | "principal";

const RISK_TIERS = new Set<CapabilityRiskTier>(["A0", "A1", "A2", "A3", "A4"]);
const CATEGORIES = new Set([
  "research",
  "workspace",
  "learning",
  "productivity",
  "creative",
  "system",
]);
const AVAILABILITIES = new Set(["available", "disabled", "unavailable"]);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function nonEmptyString(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
}

function isSemVer(value: unknown): value is string {
  return typeof value === "string" && /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(value);
}

/**
 * Maps the safe GET /api/v1/landing/capabilities projection (Landing
 * contract v1.0.0) into Chat 05's presentation-only model.
 *
 * The caller must pass the already server-resolved audience and the
 * capability list extracted by the shared frontend API transport. This
 * function does not fetch, authorize, or infer actor identity.
 */
export function normalizeLandingCapability(
  input: unknown,
  audience: LandingActorAudience,
): CapabilityCardModel | null {
  if (!isRecord(input)) return null;

  const {
    id,
    version,
    name,
    description,
    category,
    risk_tier: riskTier,
    guest_allowed: guestAllowed,
    requires_confirmation: requiresConfirmation,
    availability,
  } = input;

  if (
    !nonEmptyString(id) ||
    id.length > 100 ||
    !isSemVer(version) ||
    !nonEmptyString(name) ||
    name.length > 100 ||
    typeof description !== "string" ||
    description.length > 500 ||
    !CATEGORIES.has(String(category)) ||
    !RISK_TIERS.has(riskTier as CapabilityRiskTier) ||
    typeof guestAllowed !== "boolean" ||
    typeof requiresConfirmation !== "boolean" ||
    !AVAILABILITIES.has(String(availability))
  ) {
    return null;
  }

  // Guest discovery is restricted to explicitly guest-allowed A0 metadata.
  // A violation is rejected rather than silently displayed.
  if (audience === "guest" && (!guestAllowed || riskTier !== "A0")) {
    return null;
  }

  const projected = normalizeCapability({
    id,
    title: name,
    summary: description,
    category,
    tags: [],
    visibility: audience === "guest" ? "public" : "authenticated",
    accessRequirement: guestAllowed ? "guest" : "authenticated",
    availability: availability === "available" ? "available" : "unavailable",
    riskTier,
    version,
    maturity: {
      implemented: "unknown",
      integrated: "unknown",
      tested: "unknown",
      // Presence in the actor-filtered discovery response establishes
      // discoverability for this response, not general public exposure.
      publiclyDiscoverable: audience === "guest",
      guestEligible: guestAllowed,
    },
    destination: null,
    previewAvailable: false,
    confirmationRequired: requiresConfirmation,
    intentHints: [],
    status: null,
  });

  return projected;
}

/**
 * Atomically normalizes a capability list. A malformed item invalidates the
 * response; no partial catalogue is rendered.
 */
export function normalizeLandingCapabilityList(
  input: unknown,
  audience: LandingActorAudience,
): CapabilityCardModel[] | null {
  if (!Array.isArray(input)) return null;
  const items: CapabilityCardModel[] = [];
  for (const candidate of input) {
    const item = normalizeLandingCapability(candidate, audience);
    if (!item) return null;
    items.push(item);
  }
  return items;
}

/**
 * Normalize an untrusted Chat 05 logical catalogue page. This is an internal
 * adapter shape, not the Landing API wire envelope.
 */
export function normalizeCataloguePage(
  input: unknown,
): (CapabilityCatalogueResult & { nextCursor: string | null }) | null {
  if (!isRecord(input)) return null;

  const value = input;
  if (
    !Array.isArray(value.items) ||
    typeof value.generatedAt !== "string" ||
    Number.isNaN(Date.parse(value.generatedAt)) ||
    !(value.nextCursor === null || typeof value.nextCursor === "string")
  ) {
    return null;
  }

  const items: CapabilityCardModel[] = [];
  for (const candidate of value.items) {
    const item = normalizeCapability(candidate);
    if (!item) return null;
    items.push(item);
  }

  return {
    source: "shared-registry",
    generatedAt: value.generatedAt,
    nextCursor: value.nextCursor,
    items,
  };
}

/**
 * Recommendations reorder known IDs only. They cannot inject cards, remove
 * catalogue entries, or change visibility/access decisions.
 */
export function applyRecommendationOrder(
  items: CapabilityCardModel[],
  rankedIds: unknown,
): CapabilityCardModel[] {
  if (!Array.isArray(rankedIds)) return [...items];

  const byId = new Map(items.map((item) => [item.id, item]));
  const seen = new Set<string>();
  const ranked: CapabilityCardModel[] = [];

  for (const id of rankedIds) {
    if (typeof id !== "string" || seen.has(id)) continue;
    const item = byId.get(id);
    if (!item) continue;
    seen.add(id);
    ranked.push(item);
  }

  return [...ranked, ...items.filter((item) => !seen.has(item.id))];
}
