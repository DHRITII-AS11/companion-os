import type { CapabilityCardModel, CapabilityStatus } from "./types";

export type CapabilityStatusProjection = {
  capabilityId: string;
  sourceId: string;
  state: string;
  updatedAt: string;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function normalizeStatusProjection(value: unknown): CapabilityStatusProjection | null {
  if (!isRecord(value)) return null;
  const keys = Object.keys(value).sort();
  if (keys.join(",") !== "capabilityId,sourceId,state,updatedAt") return null;
  if (typeof value.capabilityId !== "string" || value.capabilityId.length < 1 || value.capabilityId.length > 100) return null;
  if (typeof value.sourceId !== "string" || value.sourceId.trim().length === 0 || value.sourceId.length > 120) return null;
  if (typeof value.state !== "string" || value.state.trim().length === 0 || value.state.length > 80) return null;
  if (typeof value.updatedAt !== "string" || Number.isNaN(Date.parse(value.updatedAt))) return null;
  return {
    capabilityId: value.capabilityId,
    sourceId: value.sourceId,
    state: value.state,
    updatedAt: value.updatedAt,
  };
}

/**
 * Consume a Chat 05-local read-only projection shape. This does not define
 * Chat 03's transport or event schema and never synthesizes status.
 */
export function normalizeCapabilityStatusProjections(input: unknown): CapabilityStatusProjection[] | null {
  if (!Array.isArray(input) || input.length > 5000) return null;
  const normalized: CapabilityStatusProjection[] = [];
  const seen = new Set<string>();
  for (const item of input) {
    const status = normalizeStatusProjection(item);
    if (!status || seen.has(status.capabilityId)) return null;
    seen.add(status.capabilityId);
    normalized.push(status);
  }
  return normalized;
}

/** Merge only validated status for known cards; unknown capability IDs are ignored. */
export function applyCapabilityStatusProjections(
  capabilities: readonly CapabilityCardModel[],
  input: unknown,
): CapabilityCardModel[] | null {
  const projections = normalizeCapabilityStatusProjections(input);
  if (!projections) return null;
  const byId = new Map(projections.map((item) => [item.capabilityId, item]));
  return capabilities.map((capability) => {
    const status = byId.get(capability.id);
    if (!status) return capability;
    const projectedStatus: CapabilityStatus = {
      sourceId: status.sourceId,
      state: status.state,
      updatedAt: status.updatedAt,
    };
    return { ...capability, status: projectedStatus };
  });
}
