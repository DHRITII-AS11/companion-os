import { expect, test } from "@playwright/test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { CapabilityCard } from "../../src/capabilities/CapabilityCard";
import {
  applyRecommendationOrder,
  normalizeCataloguePage,
  normalizeLandingCapability,
  normalizeLandingCapabilityList,
} from "../../src/capabilities/catalogueAdapter";
import { normalizeCapability, filterPublicCapabilities } from "../../src/capabilities/normalizeCapability";
import { buildCapabilityExplorerIA } from "../../src/capabilities/informationArchitecture";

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
  expect(result.all.map((item) => item.id)).toEqual(["research.alpha", "other.gamma", "learning.beta"]);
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


test("capability card renders semantic metadata without inventing status or maturity", () => {
  const capability = normalizeCapability({
    ...validCardInput,
    maturity: { implemented: "unknown", integrated: "unknown", tested: "unknown" },
    status: null,
    destination: null,
    previewAvailable: false,
  })!;
  const markup = renderToStaticMarkup(createElement(CapabilityCard, { capability }));

  expect(markup).toContain('<article class="cos-capability-card"');
  expect(markup).toContain("<h3");
  expect(markup).toContain("Knowledge Hub");
  expect(markup).toContain("Guest access");
  expect(markup).not.toContain("Reported capability status");
  expect(markup).not.toContain("Implemented");
  expect(markup).not.toContain("<button");
});

test("capability card only exposes an action when a consumer supplies one", () => {
  const capability = normalizeCapability(validCardInput)!;
  const withoutAction = renderToStaticMarkup(createElement(CapabilityCard, { capability }));
  const withAction = renderToStaticMarkup(createElement(CapabilityCard, { capability, onSelect: () => undefined }));
  const unavailable = normalizeCapability({ ...validCardInput, availability: "unavailable" })!;
  const unavailableMarkup = renderToStaticMarkup(createElement(CapabilityCard, {
    capability: unavailable,
    onSelect: () => undefined,
  }));

  expect(withoutAction).not.toContain("Explore capability");
  expect(withAction).toContain('aria-label="Open Knowledge Hub"');
  expect(unavailableMarkup).not.toContain("Explore capability");
});

test("capability card displays only supplied persisted status and verified maturity", () => {
  const capability = normalizeCapability({
    ...validCardInput,
    maturity: { implemented: true, integrated: false, tested: "unknown" },
    status: { sourceId: "agent-runtime", state: "running", updatedAt: "2026-12-15T00:00:00Z" },
  })!;
  const markup = renderToStaticMarkup(createElement(CapabilityCard, { capability }));

  expect(markup).toContain("Reported capability status");
  expect(markup).toContain("running");
  expect(markup).toContain("Implemented");
  expect(markup).not.toContain("Integrated");
  expect(markup).not.toContain("Tested");
});
