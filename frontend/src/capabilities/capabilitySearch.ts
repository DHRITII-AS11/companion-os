import type { CapabilityCardModel } from "./types";

const MAX_QUERY_LENGTH = 120;

function normalizeSearchText(value: string): string {
  return value.normalize("NFKC").toLocaleLowerCase().replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim();
}

export type CapabilitySearchIndexEntry = {
  capability: CapabilityCardModel;
  normalizedText: string;
};

/** Build once per ranked catalogue snapshot rather than re-normalizing every card on each keystroke. */
export function buildCapabilitySearchIndex(
  capabilities: readonly CapabilityCardModel[],
): CapabilitySearchIndexEntry[] {
  return capabilities.map((capability) => ({
    capability,
    normalizedText: normalizeSearchText([
      capability.title,
      capability.summary,
      capability.category,
      ...capability.tags,
    ].join(" ")),
  }));
}

/** Search the already loaded actor-filtered index; this is not authorization or server-wide search. */
export function searchCapabilityIndex(
  index: readonly CapabilitySearchIndexEntry[],
  rawQuery: unknown,
): CapabilityCardModel[] {
  if (typeof rawQuery !== "string") return index.map((entry) => entry.capability);
  const query = normalizeSearchText(rawQuery.slice(0, MAX_QUERY_LENGTH));
  if (!query) return index.map((entry) => entry.capability);
  const terms = query.split(" ");
  return index
    .filter((entry) => terms.every((term) => entry.normalizedText.includes(term)))
    .map((entry) => entry.capability);
}

export function searchCapabilities(
  capabilities: readonly CapabilityCardModel[],
  rawQuery: unknown,
): CapabilityCardModel[] {
  return searchCapabilityIndex(buildCapabilitySearchIndex(capabilities), rawQuery);
}
