# ADR-001 — Preserve trust boundaries and immutable release evidence

- **Status:** PROPOSED — implementation baseline; collective approval deferred
- **Date (UTC):** 2026-12-15
- **Owners:** Chat 00; producer owners retain their workstream decisions
- **Related phases/workstreams:** Phases 6–10; WS-01–WS-07
- **Supersedes / superseded by:** None

## Context
Landing v1.0.0 separates trusted server authority from browser-provided state. Workstreams own distinct producers and consumers. Phase 6 remains blocked, so no integrated candidate can be treated as release-ready. Mutable branches, isolated green CI, or a populated template cannot prove a single candidate's release readiness.

## Decision
1. Preserve server-side actor, authorization, task-state and capability-policy authority; client claims never elevate trust.
2. Bind every release evidence record to one exact 40-character source SHA and immutable artifact digest.
3. Require successful CI for that exact SHA plus migration, backup/restore, health/readiness, monitoring, rollback and production-smoke evidence.
4. Missing, skipped, cancelled, stale or differently-bound evidence is not a pass.
5. Deployment, capability execution enablement, owner approvals and final acceptance require separate explicit authorization.

## Alternatives considered
| Alternative | Benefits | Costs/risks | Reason not selected |
|---|---|---|---|
| Branch-name release identity | Simple | Mutable and ambiguous | Not reproducible |
| Infer readiness from green isolated CI | Fast | Omits integrated/device/operations evidence | False confidence |
| Enable deployment from PR workflow | Automated | Exposes privileged environment to untrusted code | Violates least privilege |

## Consequences
Release readiness is fail-closed and evidence-heavy. Teams must produce immutable, candidate-bound evidence. Phase 6/8 blockers remain visible; no deployment or acceptance is implied by this ADR.

## Evidence
- `docs/landing/PHASE_6_INTEGRATION_GOVERNANCE.md` (where present) and `docs/landing/PROJECT_STATUS.md`
- `docs/landing/PHASE_8_QA_AND_ACCEPTANCE_IMPLEMENTATION.md`
- `docs/landing/PHASE_9_RELEASE_AND_DEPLOYMENT_IMPLEMENTATION.md`
- `scripts/landing_release_evidence_gate.py`

## Follow-up
- [x] Implement structural exact-SHA release evidence validation.
- [ ] Populate from a real integrated candidate and actual operations evidence.
- [ ] Collective review/approval (deferred).
