import type { CapabilityCardModel } from "./types";

export type CapabilityDetailsProjection = {
  capabilityId: string;
  title: string;
  summary: string;
  availability: CapabilityCardModel["availability"];
  preview: "available-in-owning-module" | "metadata-only";
  destination: string | null;
  accessLabel: string;
  riskLabel: string | null;
  confirmationRequired: boolean;
};

/** Accept only same-origin absolute application paths; reject protocol-relative and malformed destinations. */
export function normalizeCapabilityDestination(value: unknown): string | null {
  if (typeof value !== "string" || value.length === 0 || value.length > 500) return null;
  if (!value.startsWith("/") || value.startsWith("//") || value.includes("\\") || /[\u0000-\u001f\u007f]/.test(value)) return null;
  try {
    const parsed = new URL(value, "https://companion-os.invalid");
    if (parsed.origin !== "https://companion-os.invalid") return null;
    return parsed.pathname + parsed.search + parsed.hash;
  } catch {
    return null;
  }
}

/** Build a detail projection without inventing preview content or destination routes. */
export function buildCapabilityDetails(capability: CapabilityCardModel): CapabilityDetailsProjection {
  const accessLabel: Record<CapabilityCardModel["accessRequirement"], string> = {
    guest: "Guest access",
    authenticated: "Sign-in required",
    role: "Role required",
    consent: "Consent required",
    unknown: "Access details unavailable",
  };

  return {
    capabilityId: capability.id,
    title: capability.title,
    summary: capability.summary,
    availability: capability.availability,
    preview: capability.previewAvailable ? "available-in-owning-module" : "metadata-only",
    destination: capability.availability === "unavailable" ? null : normalizeCapabilityDestination(capability.destination),
    accessLabel: accessLabel[capability.accessRequirement],
    riskLabel: capability.riskTier === "unknown" ? null : "Risk " + capability.riskTier,
    confirmationRequired: capability.confirmationRequired,
  };
}
