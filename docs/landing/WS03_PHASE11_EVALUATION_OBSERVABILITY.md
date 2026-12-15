# WS-03 Phase 11 — Evaluation and Observability

**Status:** Deterministic evaluation primitives implemented. Production telemetry pipeline and benchmark datasets remain pending platform/runtime integration.

## Metrics
The evaluator reports case coverage, capability-selection accuracy, groundedness pass rate, adversarial permission-denial rate, mean latency and aggregate input/output tokens. It marks human review as required and does not present these metrics as a substitute for qualitative assessment.

## Data governance
Evaluation observations should contain opaque case IDs and aggregate metrics. Do not store raw private prompts, retrieved documents, credentials or chain-of-thought in telemetry. Dataset construction must use consented, minimized and access-controlled examples.

## Evidence
- backend/app/landing/intelligence/evals.py
- backend/tests/test_landing_intelligence_quality.py

Provider-level latency/token observations and durable cost accounting remain blocked on trusted provider metadata and UsageStore injection described in Phase 7.
