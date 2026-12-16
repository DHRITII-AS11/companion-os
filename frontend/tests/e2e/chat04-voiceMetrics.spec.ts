import { expect, test } from "@playwright/test";
import { VoiceMetricsCollector } from "../../src/chat04/voiceMetrics";

test.describe("Chat 04 voice performance metrics", () => {
  test("records bounded numeric samples and computes percentile summaries", () => {
    const metrics = new VoiceMetricsCollector({ maxSamplesPerMetric: 3 });
    [10, 20, 30, 40].forEach((value) => metrics.record("time_to_first_audio_ms", value));
    const summary = metrics.snapshot().time_to_first_audio_ms;
    expect(summary).toEqual({ count: 3, min: 20, max: 40, mean: 30, p50: 30, p95: 40 });
  });

  test("rejects negative and non-finite measurements", () => {
    const metrics = new VoiceMetricsCollector();
    expect(metrics.record("interruption_latency_ms", -1)).toBe(false);
    expect(metrics.record("interruption_latency_ms", Number.NaN)).toBe(false);
    expect(metrics.record("interruption_latency_ms", Number.POSITIVE_INFINITY)).toBe(false);
    expect(metrics.snapshot()).toEqual({});
  });

  test("increments operational counters without retaining event payloads", () => {
    const metrics = new VoiceMetricsCollector();
    expect(metrics.increment("recognition_failures")).toBe(true);
    expect(metrics.increment("recognition_failures", 2)).toBe(true);
    expect(metrics.increment("session_disconnects")).toBe(true);
    expect(metrics.snapshot().recognition_failures?.max).toBe(3);
    expect(metrics.snapshot().session_disconnects?.count).toBe(1);
  });

  test("timer is stable after its first completion", () => {
    let now = 100;
    const metrics = new VoiceMetricsCollector({ now: () => now });
    const finish = metrics.startTimer();
    now = 145;
    expect(finish()).toBe(45);
    now = 200;
    expect(finish()).toBe(45);
  });

  test("clear removes all in-memory measurements", () => {
    const metrics = new VoiceMetricsCollector();
    metrics.record("audio_buffering_delay_ms", 12);
    metrics.clear();
    expect(metrics.snapshot()).toEqual({});
  });
});
