import type {
  CapabilityAccessRequirement,
  CapabilityAvailability,
  CapabilityCardModel,
  CapabilityMaturity,
  CapabilityStatus,
  CapabilityVisibility,
} from "./types";

const VISIBILITIES = new Set<CapabilityVisibility>([
  "public",
  "authenticated",
  "internal",
]);
const ACCESS_REQUIREMENTS = new Set<CapabilityAccessRequirement>([
  "guest",
  "authenticated",
  "role",
  "consent",
  "unknown",
]);
const AVAILABILITIES = new Set<CapabilityAvailability>([
  "available",
  "limited",
  "unavailable",
]);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function nonEmptyString(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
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
  ) {
    return undefined;
  }
  return {
    sourceId: value.sourceId,
    state: value.state,
    updatedAt: value.updatedAt,
  };
}

/**
 * Validate the Chat 05 presentation projection.
 *
 * Invalid or incomplete records are rejected. In particular, visibility,
 * access requirement, and availability never receive permissive defaults.
 * This is a UI/data-integrity guard only; backend authorization is mandatory.
 */
export function normalizeCapability(
  input: unknown,
): CapabilityCardModel | null {
  if (!isRecord(input)) return null;

  const tags = stringList(input.tags);
  const intentHints = stringList(input.intentHints);
  const maturity = parseMaturity(input.maturity);
  const status = parseStatus(input.status);

  if (
    !nonEmptyString(input.id) ||
    !nonEmptyString(input.title) ||
    !nonEmptyString(input.summary) ||
    !nonEmptyString(input.category) ||
    !tags ||
    !intentHints ||
    !maturity ||
    status === undefined ||
    !VISIBILITIES.has(input.visibility as CapabilityVisibility) ||
    !ACCESS_REQUIREMENTS.has(
      input.accessRequirement as CapabilityAccessRequirement,
    ) ||
    !AVAILABILITIES.has(input.availability as CapabilityAvailability) ||
    typeof input.previewAvailable !== "boolean" ||
    typeof input.confirmationRequired !== "boolean" ||
    !(input.destination === null || nonEmptyString(input.destination))
  ) {
    return null;
  }

  return {
    id: input.id.trim(),
    title: input.title.trim(),
    summary: input.summary.trim(),
    category: input.category.trim(),
    tags,
    visibility: input.visibility as CapabilityVisibility,
    accessRequirement: input.accessRequirement as CapabilityAccessRequirement,
    availability: input.availability as CapabilityAvailability,
    maturity,
    destination:
      typeof input.destination === "string" ? input.destination.trim() : null,
    previewAvailable: input.previewAvailable,
    confirmationRequired: input.confirmationRequired,
    intentHints,
    status,
  };
}

/**
 * Anonymous catalogue filtering is a presentation safeguard, not an access
 * control. The server must already have applied the authoritative policy.
 */
export function filterPublicCapabilities(
  items: CapabilityCardModel[],
): CapabilityCardModel[] {
  return items.filter(
    (item) =>
      item.visibility === "public" &&
      item.availability !== "unavailable" &&
      item.maturity.publiclyDiscoverable === true,
  );
}
