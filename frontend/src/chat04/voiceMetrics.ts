export type VoiceMetricName =
  | "time_to_first_transcription_ms"
  | "end_of_speech_detection_delay_ms"
  | "time_to_first_audio_ms"
  | "audio_buffering_delay_ms"
  | "interruption_latency_ms"
  | "session_disconnects"
  | "recognition_failures"
  | "speech_output_failures";

export type VoiceMetricSample = {
  name: VoiceMetricName;
  value: number;
  recordedAt: number;
};

export type VoiceMetricSummary = {
  count: number;
  min: number;
  max: number;
  mean: number;
  p50: number;
  p95: number;
};

export type VoiceMetricsSnapshot = Partial<Record<VoiceMetricName, VoiceMetricSummary>>;

/**
 * Bounded, in-memory voice performance collector.
 *
 * It deliberately accepts numeric measurements only: no transcript, raw audio,
 * provider credential, user identifier or session token is retained. A host may
 * export aggregate snapshots through its already-approved telemetry pipeline.
 */
export class VoiceMetricsCollector {
  private readonly samples = new Map<VoiceMetricName, number[]>();
  private readonly maxSamplesPerMetric: number;
  private readonly now: () => number;

  constructor(options: { maxSamplesPerMetric?: number; now?: () => number } = {}) {
    const requested = options.maxSamplesPerMetric ?? 100;
    this.maxSamplesPerMetric = Number.isFinite(requested)
      ? Math.max(1, Math.min(1000, Math.floor(requested)))
      : 100;
    this.now = options.now ?? (() => Date.now());
  }

  record(name: VoiceMetricName, value: number): boolean {
    if (!Number.isFinite(value) || value < 0) return false;
    const values = this.samples.get(name) ?? [];
    values.push(value);
    if (values.length > this.maxSamplesPerMetric) values.splice(0, values.length - this.maxSamplesPerMetric);
    this.samples.set(name, values);
    return true;
  }

  increment(name: "session_disconnects" | "recognition_failures" | "speech_output_failures", amount = 1): boolean {
    if (!Number.isFinite(amount) || amount <= 0) return false;
    const values = this.samples.get(name);
    const current = values?.[values.length - 1] ?? 0;
    return this.record(name, current + amount);
  }

  startTimer(): () => number {
    const startedAt = this.now();
    let completed = false;
    let elapsed = 0;
    return () => {
      if (!completed) {
        elapsed = Math.max(0, this.now() - startedAt);
        completed = true;
      }
      return elapsed;
    };
  }

  snapshot(): VoiceMetricsSnapshot {
    const result: VoiceMetricsSnapshot = {};
    for (const [name, values] of this.samples) {
      if (!values.length) continue;
      const sorted = [...values].sort((a, b) => a - b);
      const percentile = (p: number) => sorted[Math.max(0, Math.ceil(p * sorted.length) - 1)];
      result[name] = {
        count: values.length,
        min: sorted[0],
        max: sorted[sorted.length - 1],
        mean: values.reduce((sum, value) => sum + value, 0) / values.length,
        p50: percentile(0.5),
        p95: percentile(0.95),
      };
    }
    return result;
  }

  clear(): void {
    this.samples.clear();
  }
}
