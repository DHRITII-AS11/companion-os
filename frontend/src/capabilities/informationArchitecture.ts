import type { CapabilityCardModel } from "./types";

/**
 * Chat 05 browse taxonomy. Values intentionally match the Landing v1.0.0
 * category enum; labels and descriptions are presentation-only.
 */
export const CAPABILITY_CATEGORIES = [
  { id: "research", label: "Research", description: "Find, organize and reason over information.", order: 10 },
  { id: "workspace", label: "Workspaces", description: "Build and manage focused work environments.", order: 20 },
  { id: "learning", label: "Learning", description: "Learn, practise and develop skills.", order: 30 },
  { id: "productivity", label: "Productivity", description: "Plan work and manage day-to-day execution.", order: 40 },
  { id: "creative", label: "Creative", description: "Create and refine original work.", order: 50 },
  { id: "system", label: "Companion OS", description: "Explore platform-level capabilities and settings.", order: 60 },
] as const;

export type CapabilityCategoryId = (typeof CAPABILITY_CATEGORIES)[number]["id"] | "other";

export type CapabilityCategorySection = {
  id: CapabilityCategoryId;
  title: string;
  description: string;
  items: CapabilityCardModel[];
};

export type CapabilityExplorerInformationArchitecture = {
  featured: CapabilityCardModel[];
  categories: CapabilityCategorySection[];
  all: CapabilityCardModel[];
};

const CATEGORY_BY_ID = new Map(CAPABILITY_CATEGORIES.map((category) => [category.id, category]));
const CATEGORY_ORDER = new Map(CAPABILITY_CATEGORIES.map((category) => [category.id, category.order]));

function compareCards(a: CapabilityCardModel, b: CapabilityCardModel): number {
  return a.title.localeCompare(b.title, undefined, { sensitivity: "base" }) || a.id.localeCompare(b.id);
}

/**
 * Builds the browse information architecture from an already policy-filtered
 * catalogue projection. This function does not decide eligibility or access.
 *
 * featuredIds is an optional curated order supplied by product configuration.
 * Unknown IDs are ignored and cannot inject cards. Every input card remains in
 * the "all" explorer, whether featured, categorized, or not.
 */
export function buildCapabilityExplorerIA(
  items: CapabilityCardModel[],
  featuredIds: readonly string[] = [],
): CapabilityExplorerInformationArchitecture {
  const byId = new Map(items.map((item) => [item.id, item]));
  const featuredSeen = new Set<string>();
  const featured: CapabilityCardModel[] = [];

  for (const id of featuredIds) {
    const item = byId.get(id);
    if (!item || featuredSeen.has(id)) continue;
    featuredSeen.add(id);
    featured.push(item);
  }

  const grouped = new Map<CapabilityCategoryId, CapabilityCardModel[]>();
  for (const item of items) {
    const categoryId: CapabilityCategoryId = CATEGORY_BY_ID.has(item.category as Exclude<CapabilityCategoryId, "other">)
      ? (item.category as Exclude<CapabilityCategoryId, "other">)
      : "other";
    const group = grouped.get(categoryId) ?? [];
    group.push(item);
    grouped.set(categoryId, group);
  }

  const categories: CapabilityCategorySection[] = [...grouped.entries()]
    .sort(([a], [b]) => {
      const aOrder = CATEGORY_ORDER.get(a as Exclude<CapabilityCategoryId, "other">) ?? Number.MAX_SAFE_INTEGER;
      const bOrder = CATEGORY_ORDER.get(b as Exclude<CapabilityCategoryId, "other">) ?? Number.MAX_SAFE_INTEGER;
      return aOrder - bOrder || a.localeCompare(b);
    })
    .map(([id, cards]) => {
      const definition = CATEGORY_BY_ID.get(id as Exclude<CapabilityCategoryId, "other">);
      return {
        id,
        title: definition?.label ?? "Other capabilities",
        description: definition?.description ?? "Capabilities awaiting an approved browse category.",
        items: [...cards].sort(compareCards),
      };
    });

  return {
    featured,
    categories,
    // Keep the full catalogue independent of recommendation/featured output.
    all: [...items].sort(compareCards),
  };
}
