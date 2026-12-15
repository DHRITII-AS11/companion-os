import { expect, test } from "@playwright/test";
import { applyRecommendationOrder, normalizeCataloguePage } from "../../src/capabilities/catalogueAdapter";
import { normalizeCapability, filterPublicCapabilities } from "../../src/capabilities/normalizeCapability";

const validCapability = {
  id: "knowledge-hub",
  title: "Knowledge Hub",
  summary: "Organize and retrieve approved knowledge.",
  category: "knowledge",
  tags: ["research"],
  visibility: "public",
  accessRequirement: "guest",
  availability: "available",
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

test("normalizer rejects missing policy and malformed presentation fields", () => {
  expect(normalizeCapability({ ...validCapability, visibility: undefined })).toBeNull();
  expect(normalizeCapability({ ...validCapability, availability: "unknown" })).toBeNull();
  expect(normalizeCapability({ ...validCapability, status: { state: "running" } })).toBeNull();
  expect(normalizeCapability({ ...validCapability, tags: [""] })).toBeNull();
});

test("normalizer preserves unknown maturity without promoting it", () => {
  const result = normalizeCapability({
    ...validCapability,
    maturity: { implemented: true },
  });
  expect(result?.maturity.integrated).toBe("unknown");
  expect(result?.maturity.guestEligible).toBe("unknown");
});

test("public filtering excludes non-public, unavailable and unverified entries", () => {
  const publicItem = normalizeCapability(validCapability)!;
  const privateItem = normalizeCapability({ ...validCapability, id: "private", visibility: "authenticated" })!;
  const unavailableItem = normalizeCapability({ ...validCapability, id: "offline", availability: "unavailable" })!;
  const unknownMaturity = normalizeCapability({
    ...validCapability,
    id: "unknown-maturity",
    maturity: { ...validCapability.maturity, publiclyDiscoverable: "unknown" },
  })!;
  expect(filterPublicCapabilities([publicItem, privateItem, unavailableItem, unknownMaturity])).toEqual([publicItem]);
});

test("catalogue page rejects malformed envelope and any malformed record", () => {
  expect(normalizeCataloguePage({ items: [], generatedAt: "not-a-date", nextCursor: null })).toBeNull();
  expect(normalizeCataloguePage({ items: [{ ...validCapability, availability: undefined }], generatedAt: "2026-12-15T00:00:00Z", nextCursor: null })).toBeNull();
});

test("catalogue page normalizes complete response without inventing records", () => {
  const page = normalizeCataloguePage({
    items: [validCapability],
    generatedAt: "2026-12-15T00:00:00Z",
    nextCursor: "opaque-next",
  });
  expect(page?.items.map((item) => item.id)).toEqual(["knowledge-hub"]);
  expect(page?.nextCursor).toBe("opaque-next");
});

test("recommendations reorder known IDs only and retain the complete catalogue", () => {
  const first = normalizeCapability(validCapability)!;
  const second = normalizeCapability({ ...validCapability, id: "project-forge", title: "Project Forge" })!;
  const result = applyRecommendationOrder([first, second], ["project-forge", "unknown", "project-forge"]);
  expect(result.map((item) => item.id)).toEqual(["project-forge", "knowledge-hub"]);
  expect(applyRecommendationOrder([first, second], null)).toEqual([first, second]);
});
