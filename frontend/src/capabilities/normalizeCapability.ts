import type {
  CapabilityAccessRequirement,
  CapabilityAvailability,
  CapabilityCardModel,
  CapabilityMaturity,
  CapabilityRiskTier,
  CapabilityStatus,
  CapabilityVisibility,
} from "./types";

const VISIBILITIES = new Set<CapabilityVisibility>(["public", "authenticated", "internal"]);
const ACCESS_REQUIREMENTS = new Set<CapabilityAccessRequirement>([
  "guest", "authenticated", "role", "consent", "unknown",
]);
const AVAILABILITIES = new Set<CapabilityAvailability>(["available", "limited", "unavailable"]);
const RISK_TIERS = new Set<CapabilityRiskTier | "unknown">(["A0", "A1", "A2", "A3", "A4", "unknown"]);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function nonEmptyString(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
}
function isSemVer(value: unknown): value is string {
  return typeof value === "string" && /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(value);
}
function stringList(value: unknown): string[] | null {
  if (!Array.isArray(value) || !value.every(nonEmptyString)) return null;
  return value.map((item) => item.trim());
}
function maturityValue(value: unknown): boolean | "unknown" {
  return typeof value === "boolean" ? value : "unknown";
}
function parseMaturity(value: unknown): CapabilityMaturity | null {
  if (!isRecord(value)) return null;
  return {
    implemented: maturityValue(value.implemented),
    integrated: maturityValue(value.integrated),
    tested: maturityValue(value.tested),
    publiclyDiscoverable: maturityValue(value.publiclyDiscoverable),
    guestEligible: maturityValue(value.guestEligible),
  };
}
function parseStatus(value: unknown): CapabilityStatus | null | undefined {
  if (value === null || value === undefined) return null;
  if (!isRecord(value)) return undefined;
  if (
    !nonEmptyString(value.sourceId) ||
    !nonEmptyString(value.state) ||
    !nonEmptyString(value.updatedAt) ||
    Number.isNaN(Date.parse(value.updatedAt))
  ) return undefined;
  return { sourceId: value.sourceId, state: value.state, updatedAt: value.updatedAt };
}

/** Strictly validates a Chat 05 presentation projection, never authorizes it. */
export function normalizeCapability(input: unknown): CapabilityCardModel | null {
  if (!isRecord(input)) return null;
  const tags = stringList(input.tags);
  const intentHints = stringList(input.intentHints);
  const maturity = parseMaturity(input.maturity);
  const status = parseStatus(input.status);

  if (
    !nonEmptyString(input.id) ||
    !isSemVer(input.version) ||
    !nonEmptyString(input.title) ||
    !nonEmptyString(input.summary) ||
    !nonEmptyString(input.category) ||
    !tags ||
    !intentHints ||
    !maturity ||
    status === undefined ||
    !VISIBILITIES.has(input.visibility as CapabilityVisibility) ||
    !ACCESS_REQUIREMENTS.has(input.accessRequirement as CapabilityAccessRequirement) ||
    !AVAILABILITIES.has(input.availability as CapabilityAvailability) ||
    !RISK_TIERS.has(input.riskTier as CapabilityRiskTier | "unknown") ||
    typeof input.previewAvailable !== "boolean" ||
    typeof input.confirmationRequired !== "boolean" ||
    !(input.destination === null || nonEmptyString(input.destination))
  ) return null;

  return {
    id: input.id.trim(),
    version: input.version,
    title: input.title.trim(),
    summary: input.summary.trim(),
    category: input.category.trim(),
    tags,
    visibility: input.visibility as CapabilityVisibility,
    accessRequirement: input.accessRequirement as CapabilityAccessRequirement,
    availability: input.availability as CapabilityAvailability,
    riskTier: input.riskTier as CapabilityRiskTier | "unknown",
    maturity,
    destination: typeof input.destination === "string" ? input.destination.trim() : null,
    previewAvailable: input.previewAvailable,
    confirmationRequired: input.confirmationRequired,
    intentHints,
    status,
  };
}

/** Presentation safeguard only; the server remains the authorization boundary. */
export function filterPublicCapabilities(items: CapabilityCardModel[]): CapabilityCardModel[] {
  return items.filter((item) =>
    item.visibility === "public" &&
    item.availability !== "unavailable" &&
    item.maturity.publiclyDiscoverable === true
  );
}
