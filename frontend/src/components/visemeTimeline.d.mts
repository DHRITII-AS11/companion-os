export type VisemeName = "aa" | "ee" | "oh" | "fv" | "mbp" | "rest";
export type VisemeCue = { atMs: number; durationMs?: number; viseme: VisemeName };
export function normalizeVisemeCues(input: unknown, limits?: { maxCues?: number; maxTimelineMs?: number; maxDurationMs?: number }): VisemeCue[];
export function visemeAtTime(cues: VisemeCue[], timeMs: number): VisemeCue | null;
