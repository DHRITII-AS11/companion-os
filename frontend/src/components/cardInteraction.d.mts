export type CapabilityCardInteractionAction = "hover" | "focus" | "select";
export type CapabilityCardInteractionV1 = {
  version: 1;
  event_id: string;
  occurred_at: string;
  action: CapabilityCardInteractionAction;
  capability_id: string;
  correlation_id?: string;
};
export type CapabilityCardReaction = {
  interaction: "hover" | "focus" | "selected" | "idle";
  emotion: "curious" | "happy" | "neutral";
  gesture: "point" | "present" | "idle";
  holographicIntensity: number;
};
export function normalizeCapabilityCardInteraction(value: unknown): CapabilityCardInteractionV1 | null;
export function capabilityCardReaction(action: string): CapabilityCardReaction;
