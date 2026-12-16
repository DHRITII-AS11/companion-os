export type CompanionStateV1 = "idle" | "listening" | "planning" | "working" | "awaiting_approval" | "speaking" | "degraded" | "error";
export type CompanionStateSourceV1 = "intelligence" | "voice" | "ui" | "system";
export type CompanionStateDetailV1 = {
  version: 1;
  event_id: string;
  occurred_at: string;
  source: CompanionStateSourceV1;
  state: CompanionStateV1;
  task_id?: string;
  sequence?: number;
  status_version?: number;
  correlation_id?: string;
  emotion?: string;
  gesture?: string;
};
export type CompanionStateSnapshotV1 = CompanionStateDetailV1 & { task_id: string; sequence: number; status_version: number; request_id: string };
export type StateProjectionResult =
  | { status: "accepted"; detail: CompanionStateDetailV1; cursor: { sequence: number; statusVersion: number } | null; reconciled?: boolean; reconciling?: boolean }
  | { status: "gap"; taskId: string; afterSequence: number; requestedSequence: number; requestId: string }
  | { status: "stale" | "stale-snapshot"; cursor: { sequence: number; statusVersion: number } }
  | { status: "duplicate" | "invalid" | "unsolicited-snapshot" };
export function createCompanionStateProjector(options?: { maxTasks?: number; maxEvents?: number }): {
  acceptDelta(detail: unknown): StateProjectionResult;
  acceptSnapshot(detail: unknown): StateProjectionResult;
  getCursor(taskId: string): { sequence: number; statusVersion: number } | null;
  getPendingRequest(taskId: string): { requestId: string; requestedSequence: number } | null;
};
