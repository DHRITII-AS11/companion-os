import type { CapabilityCardModel } from "./types";

export type CapabilityPreferences = {
  enabled: true;
  preferredCategories: string[];
  favoriteIds: string[];
};

const ALLOWED_CATEGORIES = new Set(["research", "workspace", "learning", "productivity", "creative", "system"]);

export function normalizeCapabilityPreferences(input: unknown): CapabilityPreferences | null {
  if (typeof input !== "object" || input === null || Array.isArray(input)) return null;
  const value = input as Record<string, unknown>;
  if (Object.keys(value).sort().join(",") !== "enabled,favoriteIds,preferredCategories") return null;
  if (value.enabled !== true || !Array.isArray(value.preferredCategories) || !Array.isArray(value.favoriteIds)) return null;
  if (value.preferredCategories.length > 6 || value.favoriteIds.length > 100) return null;
  if (!value.preferredCategories.every((item) => typeof item === "string" && ALLOWED_CATEGORIES.has(item))) return null;
  if (!value.favoriteIds.every((item) => typeof item === "string" && item.length > 0 && item.length <= 100)) return null;
  return {
    enabled: true,
    preferredCategories: [...new Set(value.preferredCategories as string[])],
    favoriteIds: [...new Set(value.favoriteIds as string[])],
  };
}

/**
 * Explicit opt-in ranking overlay. It never filters cards and does not persist
 * preferences; the composition owner supplies the current consented snapshot.
 */
export function applyCapabilityPreferences(
  capabilities: readonly CapabilityCardModel[],
  input: unknown,
): CapabilityCardModel[] {
  const preferences = normalizeCapabilityPreferences(input);
  if (!preferences) return [...capabilities];
  const categoryRank = new Map(preferences.preferredCategories.map((category, index) => [category, index]));
  const favorites = new Set(preferences.favoriteIds);
  return capabilities.map((item, index) => ({ item, index })).sort((a, b) => {
    const favoriteDelta = Number(favorites.has(b.item.id)) - Number(favorites.has(a.item.id));
    if (favoriteDelta !== 0) return favoriteDelta;
    const aRank = categoryRank.get(a.item.category) ?? Number.MAX_SAFE_INTEGER;
    const bRank = categoryRank.get(b.item.category) ?? Number.MAX_SAFE_INTEGER;
    return aRank - bRank || a.index - b.index;
  }).map(({ item }) => item);
}
