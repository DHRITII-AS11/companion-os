import { expect, test } from "@playwright/test";
import { normalizeLandingCatalogueForActor } from "../../src/capabilities/capabilityAudience";
import { applyCapabilityStatusProjections } from "../../src/capabilities/capabilityStatus";
import { applyCapabilityPreferences } from "../../src/capabilities/capabilityPersonalization";
import { applyIntentDiscoveryOrder } from "../../src/capabilities/intentDiscovery";
import { searchCapabilities } from "../../src/capabilities/capabilitySearch";
import { buildCapabilityDetails } from "../../src/capabilities/capabilityDetails";

test("end-to-end discovery projection preserves policy, truthfulness and catalogue completeness", () => {
  const wireItems = [
    {
      id: "research.alpha", version: "1.0.0", name: "Research Assistant",
      description: "Find and organize reliable sources.", category: "research",
      risk_tier: "A0", guest_allowed: true, requires_confirmation: false, availability: "available",
    },
    {
      id: "learning.beta", version: "1.0.0", name: "Learning Coach",
      description: "Build a structured study plan.", category: "learning",
      risk_tier: "A0", guest_allowed: true, requires_confirmation: true, availability: "available",
    },
  ];
  const guestCards = normalizeLandingCatalogueForActor(wireItems, "guest");
  expect(guestCards).toHaveLength(2);
  expect(guestCards?.some((item) => "required_permissions" in item)).toBe(false);

  const cardsWithHints = guestCards!.map((item) => ({
    ...item,
    intentHints: item.id === "research.alpha" ? ["research"] : ["learning"],
  }));
  const withStatus = applyCapabilityStatusProjections(cardsWithHints, [{
    capabilityId: "research.alpha",
    sourceId: "persisted-task-7",
    state: "running",
    updatedAt: "2026-12-15T12:00:00Z",
  }])!;
  const personalized = applyCapabilityPreferences(withStatus, {
    enabled: true, preferredCategories: ["learning"], favoriteIds: [],
  });
  const ranked = applyIntentDiscoveryOrder(personalized, {
    intent: "research", confidence: 0.9, entities: [],
  });

  expect(ranked.map((item) => item.id)).toEqual(["research.alpha", "learning.beta"]);
  expect(ranked).toHaveLength(2);
  expect(ranked[0].status?.sourceId).toBe("persisted-task-7");
  expect(ranked[1].status).toBeNull();

  const details = buildCapabilityDetails(ranked[1]);
  expect(details.preview).toBe("metadata-only");
  expect(details.destination).toBeNull();
  expect(details.confirmationRequired).toBe(true);

  expect(searchCapabilities(ranked, "study plan").map((item) => item.id)).toEqual(["learning.beta"]);
  expect(normalizeLandingCatalogueForActor(wireItems, "unknown")).toBeNull();
});
