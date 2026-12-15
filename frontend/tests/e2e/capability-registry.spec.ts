import { expect, test } from "@playwright/test";
import {
  applyRecommendationOrder,
  normalizeCataloguePage,
  normalizeLandingCapability,
  normalizeLandingCapabilityList,
} from "../../src/capabilities/catalogueAdapter";
import { normalizeCapability, filterPublicCapabilities } from "../../src/capabilities/normalizeCapability";
import { buildCapabilityExplorerIA } from "../../src/capabilities/informationArchitecture";
import { INITIAL_CAPABILITY_EXPLORER_STATE, reduceCapabilityExplorerState, selectVisibleCapabilities } from "../../src/capabilities/explorerInteractions";
import {
  applyIntentDiscoveryOrder,
  normalizeChat03IntentClassification,
} from "../../src/capabilities/intentDiscovery";

test("information architecture groups by canonical category and retains the full explorer", () => {
  const research = normalizeCapability({ ...validCardInput, id: "research.alpha", category: "research", title: "Alpha Research" })!;
  const learning = normalizeCapability({ ...validCardInput, id: "learning.beta", category: "learning", title: "Beta Learning" })!;
  const uncategorized = normalizeCapability({ ...validCardInput, id: "other.gamma", category: "legacy-category", title: "Gamma Other" })!;

  const result = buildCapabilityExplorerIA(
    [learning, research, uncategorized],
    ["learning.beta", "missing.id", "learning.beta"],
  );

  expect(result.featured.map((item) => item.id)).toEqual(["learning.beta"]);
  expect(result.categories.map((section) => section.id)).toEqual(["research", "learning", "other"]);
  expect(result.categories[0].items.map((item) => item.id)).toEqual(["research.alpha"]);
  expect(result.categories[2].title).toBe("Other capabilities");
  expect(result.all.map((item) => item.id)).toEqual(["research.alpha", "learning.beta", "other.gamma"]);
  expect(result.all).toHaveLength(3);
});

test("information architecture does not inject unknown featured IDs or mutate source catalogue", () => {
  const first = normalizeCapability({ ...validCardInput, id: "first", title: "First", category: "research" })!;
  const second = normalizeCapability({ ...validCardInput, id: "second", title: "Second", category: "research" })!;
  const source = [second, first];

  const result = buildCapabilityExplorerIA(source, ["not-in-catalogue"]);
  expect(result.featured).toEqual([]);
  expect(result.all.map((item) => item.id)).toEqual(["first", "second"]);
  expect(source.map((item) => item.id)).toEqual(["second", "first"]);
});


const validCapability = {
  id: "knowledge.hub",
  version: "1.2.3",
  name: "Knowledge Hub",
  description: "Organize and retrieve approved knowledge.",
  category: "research",
  risk_tier: "A0",
  guest_allowed: true,
  requires_confirmation: false,
  availability: "available",
};

const validCardInput = {
  id: "knowledge-hub",
  version: "1.2.3",
  title: "Knowledge Hub",
  summary: "Organize and retrieve approved knowledge.",
  category: "knowledge",
  tags: ["research"],
  visibility: "public",
  accessRequirement: "guest",
  availability: "available",
  riskTier: "A0",
  maturity: {
    implemented: true,
    integrated: true,
    tested: true,
    publiclyDiscoverable: true,
    guestEligible: true,
  },
  destination: "/knowledge",
  previewAvailable: true,
  confirmationRequired: false,
  intentHints: ["research"],
  status: null,
};

test("Landing v1.0.0 capability projection maps to a safe guest card", () => {
  const item = normalizeLandingCapability(validCapability, "guest");
  expect(item).toMatchObject({
    id: "knowledge.hub",
    version: "1.2.3",
    title: "Knowledge Hub",
    riskTier: "A0",
    visibility: "public",
    accessRequirement: "guest",
    previewAvailable: false,
    destination: null,
  });
  expect(item?.maturity.implemented).toBe("unknown");
});

test("guest projection rejects non-A0 or non-guest-allowed capabilities", () => {
  expect(normalizeLandingCapability({ ...validCapability, risk_tier: "A1" }, "guest")).toBeNull();
  expect(normalizeLandingCapability({ ...validCapability, guest_allowed: false }, "guest")).toBeNull();
});

test("principal projection does not expose registry permissions or feature flags", () => {
  const item = normalizeLandingCapability({
    ...validCapability,
    guest_allowed: false,
    required_permissions: ["workspace.write"],
    feature_flag: "internal_rollout",
  }, "principal");
  expect(item?.accessRequirement).toBe("authenticated");
  expect(item).not.toHaveProperty("required_permissions");
  expect(item).not.toHaveProperty("feature_flag");
});

test("contract projection rejects malformed metadata and non-semver versions", () => {
  expect(normalizeLandingCapability({ ...validCapability, version: "1.2" }, "guest")).toBeNull();
  expect(normalizeLandingCapability({ ...validCapability, availability: "unknown" }, "guest")).toBeNull();
  expect(normalizeLandingCapability({ ...validCapability, requires_confirmation: "false" }, "guest")).toBeNull();
});

test("Landing capability list is all-or-nothing", () => {
  expect(normalizeLandingCapabilityList([validCapability], "guest")).toHaveLength(1);
  expect(normalizeLandingCapabilityList([validCapability, { ...validCapability, id: "" }], "guest")).toBeNull();
  expect(normalizeLandingCapabilityList({}, "guest")).toBeNull();
});

test("normalizer rejects missing policy and malformed presentation fields", () => {
  expect(normalizeCapability({ ...validCardInput, visibility: undefined })).toBeNull();
  expect(normalizeCapability({ ...validCardInput, availability: "unknown" })).toBeNull();
  expect(normalizeCapability({ ...validCardInput, status: { state: "running" } })).toBeNull();
  expect(normalizeCapability({ ...validCardInput, tags: [""] })).toBeNull();
});

test("normalizer preserves unknown maturity without promoting it", () => {
  const result = normalizeCapability({
    ...validCardInput,
    maturity: { implemented: true },
  });
  expect(result?.maturity.integrated).toBe("unknown");
  expect(result?.maturity.guestEligible).toBe("unknown");
});

test("public filtering excludes non-public, unavailable and unverified entries", () => {
  const publicItem = normalizeCapability(validCardInput)!;
  const privateItem = normalizeCapability({ ...validCardInput, id: "private", visibility: "authenticated" })!;
  const unavailableItem = normalizeCapability({ ...validCardInput, id: "offline", availability: "unavailable" })!;
  const unknownMaturity = normalizeCapability({
    ...validCardInput,
    id: "unknown-maturity",
    maturity: { ...validCardInput.maturity, publiclyDiscoverable: "unknown" },
  })!;
  expect(filterPublicCapabilities([publicItem, privateItem, unavailableItem, unknownMaturity])).toEqual([publicItem]);
});

test("catalogue page rejects malformed envelope and any malformed record", () => {
  expect(normalizeCataloguePage({ items: [], generatedAt: "not-a-date", nextCursor: null })).toBeNull();
  expect(normalizeCataloguePage({ items: [{ ...validCardInput, availability: undefined }], generatedAt: "2026-12-15T00:00:00Z", nextCursor: null })).toBeNull();
});

test("recommendations reorder known IDs only and retain the complete catalogue", () => {
  const first = normalizeCapability(validCardInput)!;
  const second = normalizeCapability({ ...validCardInput, id: "project.forge", title: "Project Forge" })!;
  const result = applyRecommendationOrder([first, second], ["project.forge", "unknown", "project.forge"]);
  expect(result.map((item) => item.id)).toEqual(["project.forge", "knowledge-hub"]);
  expect(applyRecommendationOrder([first, second], null)).toEqual([first, second]);
});


test("explorer view transitions retain the full catalogue and clear stale selection", () => {
  const research = normalizeCapability({ ...validCardInput, id: "research.alpha", category: "research", title: "Alpha" })!;
  const learning = normalizeCapability({ ...validCardInput, id: "learning.beta", category: "learning", title: "Beta" })!;
  const unavailable = normalizeCapability({ ...validCardInput, id: "offline", availability: "unavailable" })!;
  const ia = buildCapabilityExplorerIA([research, learning, unavailable], ["learning.beta"]);
  const state = reduceCapabilityExplorerState(INITIAL_CAPABILITY_EXPLORER_STATE, { type: "select-view", view: "all" }, ia.all);
  expect(state.view).toBe("all");
  expect(selectVisibleCapabilities(state, ia.featured, ia.categories, ia.all).map((item) => item.id)).toEqual(["research.alpha", "learning.beta", "offline"]);
  expect(reduceCapabilityExplorerState(state, { type: "select-category", category: "learning" }, ia.all)).toMatchObject({ view: "categories", category: "learning" });
});

test("explorer category filtering and capability selection fail closed", () => {
  const research = normalizeCapability({ ...validCardInput, id: "research.alpha", category: "research" })!;
  const unavailable = normalizeCapability({ ...validCardInput, id: "offline", availability: "unavailable" })!;
  const ia = buildCapabilityExplorerIA([research, unavailable]);
  const categoryState = reduceCapabilityExplorerState(INITIAL_CAPABILITY_EXPLORER_STATE, { type: "select-category", category: "research" }, ia.all);
  expect(selectVisibleCapabilities(categoryState, ia.featured, ia.categories, ia.all).map((item) => item.id)).toEqual(["research.alpha"]);
  const selected = reduceCapabilityExplorerState(categoryState, { type: "select-capability", capabilityId: "research.alpha" }, ia.all);
  expect(selected.selectedCapabilityId).toBe("research.alpha");
  expect(reduceCapabilityExplorerState(selected, { type: "select-capability", capabilityId: "offline" }, ia.all)).toEqual(selected);
  expect(reduceCapabilityExplorerState(selected, { type: "select-capability", capabilityId: "unknown" }, ia.all)).toEqual(selected);
  expect(reduceCapabilityExplorerState(selected, { type: "close-capability" }, ia.all).selectedCapabilityId).toBeNull();
});

test("Chat 03 intent discovery ranks exact matching hints without removing catalogue entries", () => {
  const research = normalizeCapability({
    ...validCardInput, id: "research.alpha", title: "Research", intentHints: ["research"],
  })!;
  const learning = normalizeCapability({
    ...validCardInput, id: "learning.beta", title: "Learning", intentHints: ["learning"],
  })!;
  const source = [learning, research];

  const result = applyIntentDiscoveryOrder(source, {
    intent: "research", confidence: 0.91, entities: ["topic"],
  });

  expect(result.map((item) => item.id)).toEqual(["research.alpha", "learning.beta"]);
  expect(result).toHaveLength(source.length);
  expect(source.map((item) => item.id)).toEqual(["learning.beta", "research.alpha"]);
});

test("Chat 03 intent discovery preserves neutral order for invalid or low-confidence signals", () => {
  const first = normalizeCapability({ ...validCardInput, id: "first", intentHints: ["research"] })!;
  const second = normalizeCapability({ ...validCardInput, id: "second", intentHints: ["learning"] })!;
  const source = [first, second];

  expect(applyIntentDiscoveryOrder(source, null)).toEqual(source);
  expect(applyIntentDiscoveryOrder(source, {
    intent: "learning", confidence: 0.59, entities: [],
  })).toEqual(source);
  expect(applyIntentDiscoveryOrder(source, {
    intent: "learning", confidence: 1.2, entities: [],
  })).toEqual(source);
  expect(applyIntentDiscoveryOrder(source, {
    intent: "learning", confidence: 0.9, entities: [], extra: true,
  })).toEqual(source);
});

test("Chat 03 intent classification adapter validates the exact bounded output shape", () => {
  expect(normalizeChat03IntentClassification({
    intent: "research", confidence: 0.8, entities: ["topic"],
  })).toEqual({ intent: "research", confidence: 0.8, entities: ["topic"] });
  expect(normalizeChat03IntentClassification({
    intent: "", confidence: 0.8, entities: [],
  })).toBeNull();
  expect(normalizeChat03IntentClassification({
    intent: "research", confidence: Number.NaN, entities: [],
  })).toBeNull();
  expect(normalizeChat03IntentClassification({
    intent: "research", confidence: 0.8, entities: Array(13).fill("x"),
  })).toBeNull();
});

test("intent hints match exactly after case and whitespace normalization", () => {
  const exact = normalizeCapability({
    ...validCardInput, id: "exact", intentHints: ["  Project   planning "],
  })!;
  const partial = normalizeCapability({
    ...validCardInput, id: "partial", intentHints: ["planning"],
  })!;
  expect(applyIntentDiscoveryOrder([partial, exact], {
    intent: "project planning", confidence: 0.8, entities: [],
  }).map((item) => item.id)).toEqual(["exact", "partial"]);
});


import {
  buildCapabilityDetails,
  normalizeCapabilityDestination,
} from "../../src/capabilities/capabilityDetails";

test("capability details use metadata-only fallback and omit unknown risk", () => {
  const capability = normalizeCapability({ ...validCardInput, previewAvailable: false, destination: null, riskTier: "unknown" })!;
  const details = buildCapabilityDetails(capability);
  expect(details.preview).toBe("metadata-only");
  expect(details.destination).toBeNull();
  expect(details.riskLabel).toBeNull();
  expect(details.title).toBe(capability.title);
});

test("capability details accept only safe same-origin application destinations", () => {
  expect(normalizeCapabilityDestination("/academy/knowledge")).toBe("/academy/knowledge");
  expect(normalizeCapabilityDestination("/workspace?id=2#tasks")).toBe("/workspace?id=2#tasks");
  expect(normalizeCapabilityDestination("//evil.example/path")).toBeNull();
  expect(normalizeCapabilityDestination("https://evil.example/path")).toBeNull();
  expect(normalizeCapabilityDestination("/\\\\evil.example")).toBeNull();
  expect(normalizeCapabilityDestination("/bad\\u0000path")).toBeNull();
});

test("unavailable capability details never expose a destination", () => {
  const capability = normalizeCapability({
    ...validCardInput, availability: "unavailable", destination: "/academy",
  })!;
  expect(buildCapabilityDetails(capability).destination).toBeNull();
});


import {
  applyCapabilityStatusProjections,
  normalizeCapabilityStatusProjections,
} from "../../src/capabilities/capabilityStatus";

test("persisted capability status is merged only into known cards", () => {
  const known = normalizeCapability(validCardInput)!;
  const input = [{
    capabilityId: known.id,
    sourceId: "task-42",
    state: "running",
    updatedAt: "2026-12-15T12:00:00Z",
  }, {
    capabilityId: "not-in-catalogue",
    sourceId: "task-99",
    state: "complete",
    updatedAt: "2026-12-15T12:01:00Z",
  }];
  const result = applyCapabilityStatusProjections([known], input)!;
  expect(result).toHaveLength(1);
  expect(result[0].status).toEqual({
    sourceId: "task-42", state: "running", updatedAt: "2026-12-15T12:00:00Z",
  });
});

test("status projection rejects malformed, duplicate and oversized data atomically", () => {
  expect(normalizeCapabilityStatusProjections([{ capabilityId: "x", sourceId: "s", state: "ok", updatedAt: "bad" }])).toBeNull();
  expect(normalizeCapabilityStatusProjections([{ capabilityId: "x", sourceId: "s", state: "ok", updatedAt: "2026-12-15T12:00:00Z", extra: true }])).toBeNull();
  const duplicate = [
    { capabilityId: "x", sourceId: "s1", state: "ok", updatedAt: "2026-12-15T12:00:00Z" },
    { capabilityId: "x", sourceId: "s2", state: "done", updatedAt: "2026-12-15T12:01:00Z" },
  ];
  expect(normalizeCapabilityStatusProjections(duplicate)).toBeNull();
  expect(normalizeCapabilityStatusProjections(Array(5001).fill(duplicate[0]))).toBeNull();
});

test("missing status leaves the existing catalogue projection unchanged", () => {
  const known = normalizeCapability(validCardInput)!;
  expect(applyCapabilityStatusProjections([known], null)).toBeNull();
  expect(known.status).toBeNull();
});


import { normalizeLandingCatalogueForActor } from "../../src/capabilities/capabilityAudience";

test("guest audience accepts only explicitly guest-allowed A0 registry records", () => {
  const base = {
    id: "public.research", version: "1.0.0", name: "Public Research",
    description: "A public research capability.", category: "research",
    risk_tier: "A0", guest_allowed: true, requires_confirmation: false, availability: "available",
  };
  expect(normalizeLandingCatalogueForActor([base], "guest")?.map((item) => item.id)).toEqual(["public.research"]);
  expect(normalizeLandingCatalogueForActor([{ ...base, risk_tier: "A1" }], "guest")).toBeNull();
  expect(normalizeLandingCatalogueForActor([{ ...base, guest_allowed: false }], "guest")).toBeNull();
});

test("guest audience boundary fails closed for missing or untrusted audience values", () => {
  const base = {
    id: "private.research", version: "1.0.0", name: "Private Research",
    description: "An authenticated research capability.", category: "research",
    risk_tier: "A1", guest_allowed: false, requires_confirmation: true, availability: "available",
  };
  expect(normalizeLandingCatalogueForActor([base], "principal")?.[0].accessRequirement).toBe("authenticated");
  expect(normalizeLandingCatalogueForActor([base], undefined)).toBeNull();
  expect(normalizeLandingCatalogueForActor([base], "admin")).toBeNull();
  expect(normalizeLandingCatalogueForActor([base], "guest ")).toBeNull();
});


import {
  applyCapabilityPreferences,
  normalizeCapabilityPreferences,
} from "../../src/capabilities/capabilityPersonalization";

test("explicit capability preferences rank favorites and categories without filtering", () => {
  const research = normalizeCapability({ ...validCardInput, id: "research", category: "research" })!;
  const learning = normalizeCapability({ ...validCardInput, id: "learning", category: "learning" })!;
  const creative = normalizeCapability({ ...validCardInput, id: "creative", category: "creative" })!;
  const result = applyCapabilityPreferences([research, learning, creative], {
    enabled: true, preferredCategories: ["learning"], favoriteIds: ["creative"],
  });
  expect(result.map((item) => item.id)).toEqual(["creative", "learning", "research"]);
  expect(result).toHaveLength(3);
});

test("invalid, disabled and unbounded preference snapshots preserve neutral order", () => {
  const first = normalizeCapability({ ...validCardInput, id: "first" })!;
  const second = normalizeCapability({ ...validCardInput, id: "second" })!;
  expect(normalizeCapabilityPreferences({ enabled: false, preferredCategories: [], favoriteIds: [] })).toBeNull();
  expect(normalizeCapabilityPreferences({ enabled: true, preferredCategories: ["unknown"], favoriteIds: [] })).toBeNull();
  expect(applyCapabilityPreferences([first, second], { enabled: true, preferredCategories: [], favoriteIds: Array(101).fill("x") }))
    .toEqual([first, second]);
  expect(applyCapabilityPreferences([first, second], null)).toEqual([first, second]);
});


import { searchCapabilities } from "../../src/capabilities/capabilitySearch";

test("capability search matches title, summary, category and tags with AND terms", () => {
  const first = normalizeCapability({ ...validCardInput, id: "first", title: "Research Assistant", summary: "Find reliable sources", category: "research", tags: ["papers"] })!;
  const second = normalizeCapability({ ...validCardInput, id: "second", title: "Learning Coach", summary: "Research study plans", category: "learning", tags: ["practice"] })!;
  const third = normalizeCapability({ ...validCardInput, id: "third", title: "Creative Studio", summary: "Design assets", category: "creative", tags: ["research"] })!;
  expect(searchCapabilities([first, second, third], "research study").map((item) => item.id)).toEqual(["second"]);
  expect(searchCapabilities([first, second, third], "papers").map((item) => item.id)).toEqual(["first"]);
  expect(searchCapabilities([first, second, third], "creative").map((item) => item.id)).toEqual(["third"]);
});

test("capability search handles empty, malformed and bounded queries safely", () => {
  const first = normalizeCapability(validCardInput)!;
  expect(searchCapabilities([first], "")).toEqual([first]);
  expect(searchCapabilities([first], null)).toEqual([first]);
  expect(searchCapabilities([first], "   \\u0000 ")).toEqual([first]);
  expect(searchCapabilities([first], "x".repeat(500))).toHaveLength(0);
});


import {
  buildCapabilitySearchIndex,
  searchCapabilityIndex,
} from "../../src/capabilities/capabilitySearch";

test("search index reuses normalized records and preserves complete catalogue", () => {
  const items = Array.from({ length: 1200 }, (_, index) => normalizeCapability({
    ...validCardInput,
    id: "capability-" + index,
    title: index === 1199 ? "Distinctive Performance Target" : "Capability " + index,
    summary: "Large catalogue fixture",
  })!);
  const index = buildCapabilitySearchIndex(items);
  const results = searchCapabilityIndex(index, "distinctive performance");
  expect(results.map((item) => item.id)).toEqual(["capability-1199"]);
  expect(searchCapabilityIndex(index, "")).toHaveLength(1200);
  expect(items).toHaveLength(1200);
});
