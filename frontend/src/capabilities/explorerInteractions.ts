import type { CapabilityCardModel } from "./types";
import type { CapabilityCategoryId } from "./informationArchitecture";

export type CapabilityExplorerView = "featured" | "categories" | "all";

export type CapabilityExplorerState = {
  view: CapabilityExplorerView;
  category: CapabilityCategoryId | null;
  selectedCapabilityId: string | null;
};

export type CapabilityExplorerEvent =
  | { type: "select-view"; view: CapabilityExplorerView }
  | { type: "select-category"; category: CapabilityCategoryId }
  | { type: "clear-category" }
  | { type: "select-capability"; capabilityId: string }
  | { type: "close-capability" };

export const INITIAL_CAPABILITY_EXPLORER_STATE: CapabilityExplorerState = {
  view: "featured",
  category: null,
  selectedCapabilityId: null,
};

/**
 * Pure presentation-state reducer. It never changes catalogue eligibility,
 * availability, authorization, routing, or execution state.
 */
export function reduceCapabilityExplorerState(
  state: CapabilityExplorerState,
  event: CapabilityExplorerEvent,
  catalogue: readonly CapabilityCardModel[],
): CapabilityExplorerState {
  switch (event.type) {
    case "select-view":
      return { ...state, view: event.view, category: null, selectedCapabilityId: null };
    case "select-category":
      return { ...state, view: "categories", category: event.category, selectedCapabilityId: null };
    case "clear-category":
      return { ...state, view: "categories", category: null, selectedCapabilityId: null };
    case "select-capability": {
      const capability = catalogue.find((item) => item.id === event.capabilityId);
      if (!capability || capability.availability === "unavailable") return state;
      return { ...state, selectedCapabilityId: capability.id };
    }
    case "close-capability":
      return { ...state, selectedCapabilityId: null };
    default:
      return state;
  }
}

/** Derive visible cards without ever dropping entries from the source catalogue. */
export function selectVisibleCapabilities(
  state: CapabilityExplorerState,
  featured: readonly CapabilityCardModel[],
  categories: readonly { id: CapabilityCategoryId; items: readonly CapabilityCardModel[] }[],
  all: readonly CapabilityCardModel[],
): CapabilityCardModel[] {
  if (state.view === "featured") return [...featured];
  if (state.view === "all") return [...all];
  if (!state.category) return categories.flatMap((section) => [...section.items]);
  return [...(categories.find((section) => section.id === state.category)?.items ?? [])];
}
