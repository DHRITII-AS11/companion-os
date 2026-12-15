import type { CapabilityCardModel } from "./types";

const MAX_QUERY_LENGTH = 120;

function normalizeSearchText(value: string): string {
  return value.normalize("NFKC").toLocaleLowerCase().replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim();
}

/**
 * Search the already loaded, actor-filtered cards. This is a local discovery
 * filter, not a server-wide query or access-control mechanism.
 */
export function searchCapabilities(
  capabilities: readonly CapabilityCardModel[],
  rawQuery: unknown,
): CapabilityCardModel[] {
  if (typeof rawQuery !== "string") return [...capabilities];
  const query = normalizeSearchText(rawQuery.slice(0, MAX_QUERY_LENGTH));
  if (!query) return [...capabilities];
  const terms = query.split(" ");
  return capabilities.filter((capability) => {
    const haystack = normalizeSearchText([
      capability.title,
      capability.summary,
      capability.category,
      ...capability.tags,
    ].join(" "));
    return terms.every((term) => haystack.includes(term));
  });
}
