import type { CapabilityCardModel, CapabilityCatalogueResult } from "./types";
import { normalizeCapability } from "./normalizeCapability";

export type NormalizedCataloguePage = CapabilityCatalogueResult & {
  nextCursor: string | null;
};

/**
 * Normalize an untrusted catalogue response at the Chat 05 presentation
 * boundary. This deliberately accepts no endpoint or upstream field-name
 * assumptions: Chat 00's canonical projection must be mapped before use.
 */
export function normalizeCataloguePage(
  input: unknown,
): NormalizedCataloguePage | null {
  if (
    typeof input !== "object" ||
    input === null ||
    Array.isArray(input)
  ) {
    return null;
  }

  const value = input as Record<string, unknown>;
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
 * Intersect ranking IDs with the already-authorized catalogue. Unknown,
 * duplicate and non-catalogue IDs are ignored; the full catalogue is retained.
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
