import { normalizeLandingCapabilityList, type LandingActorAudience } from "./catalogueAdapter";
import type { CapabilityCardModel } from "./types";

/**
 * Fail-closed consumer boundary for the trusted actor audience resolved by
 * the session/policy layer. This value is never accepted from URL/query input.
 */
export function normalizeLandingCatalogueForActor(
  input: unknown,
  actorAudience: unknown,
): CapabilityCardModel[] | null {
  if (actorAudience !== "guest" && actorAudience !== "principal") return null;
  return normalizeLandingCapabilityList(input, actorAudience as LandingActorAudience);
}
