import { useMemo, useState } from "react";
import type { CapabilityCardModel } from "./types";
import { CapabilityCard, CapabilityCardGrid } from "./CapabilityCard";
import { buildCapabilityExplorerIA } from "./informationArchitecture";
import { INITIAL_CAPABILITY_EXPLORER_STATE, reduceCapabilityExplorerState, selectVisibleCapabilities } from "./explorerInteractions";
import { applyIntentDiscoveryOrder, hasIntentDiscoveryMatch } from "./intentDiscovery";
import { applyCapabilityPreferences } from "./capabilityPersonalization";
import { searchCapabilities } from "./capabilitySearch";
import "./capabilityExplorer.css";
import "./capabilityDetails.css";
import { CapabilityDetailsPanel } from "./CapabilityDetailsPanel";

export type CapabilityExplorerProps = {
  capabilities: CapabilityCardModel[];
  featuredIds?: readonly string[];
  onCapabilitySelect?: (capability: CapabilityCardModel) => void;
  /** Validated output from Chat 03 intent_classification; never raw user text. */
  intentClassification?: unknown;
  /** Explicit, consented in-memory preference projection; never read from storage here. */
  preferences?: unknown;
};

/** Interactive discovery surface over an already policy-filtered projection. */
export function CapabilityExplorer({ capabilities, featuredIds = [], onCapabilitySelect, intentClassification, preferences }: CapabilityExplorerProps) {
  const architecture = useMemo(() => buildCapabilityExplorerIA(capabilities, featuredIds), [capabilities, featuredIds]);
  const [state, setState] = useState(INITIAL_CAPABILITY_EXPLORER_STATE);
  const [searchQuery, setSearchQuery] = useState("");
  const baseVisible = selectVisibleCapabilities(state, architecture.featured, architecture.categories, architecture.all);
  const hasIntentMatch = hasIntentDiscoveryMatch(baseVisible, intentClassification);
  const personalized = applyCapabilityPreferences(baseVisible, preferences);
  const rankedVisible = applyIntentDiscoveryOrder(personalized, intentClassification);
  const visible = searchCapabilities(rankedVisible, searchQuery);
  const dispatch = (event: Parameters<typeof reduceCapabilityExplorerState>[1]) =>
    setState((current) => reduceCapabilityExplorerState(current, event, architecture.all));

  return (
    <section className="cos-capability-explorer" aria-label="Capability explorer">
      <nav className="cos-capability-explorer__views" aria-label="Capability views">
        <button type="button" aria-pressed={state.view === "featured"} onClick={() => dispatch({ type: "select-view", view: "featured" })}>Featured</button>
        <button type="button" aria-pressed={state.view === "categories"} onClick={() => dispatch({ type: "select-view", view: "categories" })}>Browse categories</button>
        <button type="button" aria-pressed={state.view === "all"} onClick={() => dispatch({ type: "select-view", view: "all" })}>All capabilities</button>
      </nav>
      <div className="cos-capability-explorer__search">\n        <label htmlFor="cos-capability-search">Search capabilities</label>\n        <input id="cos-capability-search" type="search" maxLength={120} value={searchQuery} onChange={(event) => setSearchQuery(event.target.value)} placeholder="Search by name, description, tag or category" />\n      </div>\n      {state.view === "categories" && (
        <nav className="cos-capability-explorer__categories" aria-label="Filter by category">
          <button type="button" aria-pressed={state.category === null} onClick={() => dispatch({ type: "clear-category" })}>All categories</button>
          {architecture.categories.map((section) => (
            <button key={section.id} type="button" aria-pressed={state.category === section.id}
              onClick={() => dispatch({ type: "select-category", category: section.id })}>
              {section.title} <span>({section.items.length})</span>
            </button>
          ))}
        </nav>
      )}
      {state.selectedCapabilityId && (() => { const selected = architecture.all.find((item) => item.id === state.selectedCapabilityId && item.availability !== "unavailable"); return selected ? <CapabilityDetailsPanel capability={selected} onClose={() => dispatch({ type: "close-capability" })} /> : null; })()}
      <p className="cos-capability-explorer__count" aria-live="polite">
        {hasIntentMatch ? "Suggested for your goal · " : ""}{visible.length} {visible.length === 1 ? "capability" : "capabilities"}
      </p>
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
          {state.view === "featured" ? "No featured capabilities are configured yet." : "No capabilities are available in this view."}
        </p>
      )}
    </section>
  );
}
