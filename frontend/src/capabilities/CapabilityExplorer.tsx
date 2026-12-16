import { useEffect, useId, useMemo, useState } from "react";
import type { CapabilityCardModel } from "./types";
import { CapabilityCard, CapabilityCardGrid } from "./CapabilityCard";
import { buildCapabilityExplorerIA } from "./informationArchitecture";
import { INITIAL_CAPABILITY_EXPLORER_STATE, reduceCapabilityExplorerState, selectVisibleCapabilities } from "./explorerInteractions";
import { applyIntentDiscoveryOrder, hasIntentDiscoveryMatch } from "./intentDiscovery";
import { applyCapabilityPreferences } from "./capabilityPersonalization";
import { buildCapabilitySearchIndex, searchCapabilityIndex } from "./capabilitySearch";
import { CapabilityDetailsPanel } from "./CapabilityDetailsPanel";
import "./capabilityExplorer.css";
import "./capabilityDetails.css";

export type CapabilityExplorerProps = {
  capabilities: CapabilityCardModel[];
  featuredIds?: readonly string[];
  /** Initial browse mode selected by the containing workspace surface. */
  initialView?: "featured" | "categories" | "all";
  onCapabilitySelect?: (capability: CapabilityCardModel) => void;
  /** Validated output from Chat 03 intent_classification; never raw user text. */
  intentClassification?: unknown;
  /** Explicit, consented in-memory preference projection; never read from storage here. */
  preferences?: unknown;
};

/** Interactive discovery surface over an already policy-filtered projection. */
export function CapabilityExplorer({
  capabilities,
  featuredIds = [],
  initialView = "featured",
  onCapabilitySelect,
  intentClassification,
  preferences,
}: CapabilityExplorerProps) {
  const architecture = useMemo(
    () => buildCapabilityExplorerIA(capabilities, featuredIds),
    [capabilities, featuredIds],
  );
  const [state, setState] = useState(() => ({ ...INITIAL_CAPABILITY_EXPLORER_STATE, view: initialView }));
  const [searchQuery, setSearchQuery] = useState("");
  const searchId = useId();
  const resultsId = useId();
  const countId = useId();

  const baseVisible = useMemo(
    () => selectVisibleCapabilities(state, architecture.featured, architecture.categories, architecture.all),
    [state, architecture],
  );
  const personalized = useMemo(
    () => applyCapabilityPreferences(baseVisible, preferences),
    [baseVisible, preferences],
  );
  const rankedVisible = useMemo(
    () => applyIntentDiscoveryOrder(personalized, intentClassification),
    [personalized, intentClassification],
  );
  const searchIndex = useMemo(() => buildCapabilitySearchIndex(rankedVisible), [rankedVisible]);
  const visible = useMemo(() => searchCapabilityIndex(searchIndex, searchQuery), [searchIndex, searchQuery]);
  const hasIntentMatch = useMemo(() => hasIntentDiscoveryMatch(visible, intentClassification), [visible, intentClassification]);

  const dispatch = (event: Parameters<typeof reduceCapabilityExplorerState>[1]) =>
    setState((current) => reduceCapabilityExplorerState(current, event, architecture.all));

  useEffect(() => {
    if (!state.selectedCapabilityId) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setState((current) => reduceCapabilityExplorerState(current, { type: "close-capability" }, architecture.all));
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [state.selectedCapabilityId, architecture.all]);

  const selectedCapability = state.selectedCapabilityId
    ? architecture.all.find((item) => item.id === state.selectedCapabilityId && item.availability !== "unavailable") ?? null
    : null;

  return (
    <section className="cos-capability-explorer" aria-label="Capability explorer">
      <nav className="cos-capability-explorer__views" aria-label="Capability views">
        <button type="button" aria-pressed={state.view === "featured"} aria-controls={resultsId}
          onClick={() => dispatch({ type: "select-view", view: "featured" })}>Featured</button>
        <button type="button" aria-pressed={state.view === "categories"} aria-controls={resultsId}
          onClick={() => dispatch({ type: "select-view", view: "categories" })}>Browse categories</button>
        <button type="button" aria-pressed={state.view === "all"} aria-controls={resultsId}
          onClick={() => dispatch({ type: "select-view", view: "all" })}>All capabilities</button>
      </nav>

      <div className="cos-capability-explorer__search">
        <label htmlFor={searchId}>Search capabilities</label>
        <input id={searchId} type="search" maxLength={120} value={searchQuery}
          aria-describedby={countId}
          onChange={(event) => setSearchQuery(event.target.value)}
          placeholder="Search by name, description, tag or category" />
      </div>

      {state.view === "categories" && (
        <nav className="cos-capability-explorer__categories" aria-label="Filter by category">
          <button type="button" aria-pressed={state.category === null} aria-controls={resultsId}
            onClick={() => dispatch({ type: "clear-category" })}>All categories</button>
          {architecture.categories.map((section) => (
            <button key={section.id} type="button" aria-pressed={state.category === section.id}
              aria-controls={resultsId}
              onClick={() => dispatch({ type: "select-category", category: section.id })}>
              {section.title} <span>({section.items.length})</span>
            </button>
          ))}
        </nav>
      )}

      {selectedCapability && (
        <CapabilityDetailsPanel
          capability={selectedCapability}
          onClose={() => dispatch({ type: "close-capability" })}
        />
      )}

      <p id={countId} className="cos-capability-explorer__count" aria-live="polite" aria-atomic="true">
        {hasIntentMatch ? "Suggested for your goal · " : ""}
        {visible.length} {visible.length === 1 ? "capability" : "capabilities"}
      </p>

      <div id={resultsId} className="cos-capability-explorer__results" aria-label="Capability results">
        {visible.length ? (
          <CapabilityCardGrid>
            {visible.map((capability) => (
              <CapabilityCard key={capability.id} capability={capability}
                onSelect={(selected) => {
                  dispatch({ type: "select-capability", capabilityId: selected.id });
                  onCapabilitySelect?.(selected);
                }} />
            ))}
          </CapabilityCardGrid>
        ) : (
          <p className="cos-capability-explorer__empty" role="status">
            {searchQuery.trim()
              ? "No capabilities match this search in the current view."
              : state.view === "featured"
                ? "No featured capabilities are configured yet."
                : "No capabilities are available in this view."}
          </p>
        )}
      </div>
    </section>
  );
}
