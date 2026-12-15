/**
 * Chat 05 presentation types.
 *
 * These types describe a read-only card projection, not the canonical
 * capability registry or an executable capability definition.
 */

export type CapabilityVisibility = "public" | "authenticated" | "internal";
export type CapabilityAvailability = "available" | "limited" | "unavailable";
export type CapabilityAccessRequirement =
  | "guest"
  | "authenticated"
  | "role"
  | "consent"
  | "unknown";

export type CapabilityMaturity = {
  implemented: boolean | "unknown";
  integrated: boolean | "unknown";
  tested: boolean | "unknown";
  publiclyDiscoverable: boolean | "unknown";
  guestEligible: boolean | "unknown";
};

export type CapabilityStatus = {
  sourceId: string;
  state: string;
  updatedAt: string;
};

export type CapabilityCardModel = {
  id: string;
  title: string;
  summary: string;
  category: string;
  tags: string[];
  visibility: CapabilityVisibility;
  accessRequirement: CapabilityAccessRequirement;
  availability: CapabilityAvailability;
  maturity: CapabilityMaturity;
  destination: string | null;
  previewAvailable: boolean;
  confirmationRequired: boolean;
  intentHints: string[];
  status: CapabilityStatus | null;
};

export type CapabilityCatalogueResult = {
  items: CapabilityCardModel[];
  source: "shared-registry";
  generatedAt: string;
};
