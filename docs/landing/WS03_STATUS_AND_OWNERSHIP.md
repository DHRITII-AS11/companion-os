# Chat 03 — Workstream Status and Ownership

**Last updated:** 2026-12-15  
**Workstream:** WS-03 — AI Intelligence and Agent Orchestration  
**Authority:** Chat 00 architecture decision recorded in PR #41 comment 7724188966.

## Current status
- Phase 0 repository audit: deliverables complete.
- Architecture: approved by Chat 00.
- Phase 0 final acceptance: pending verification of this status/ownership record, PR update and exact-head CI.
- PR #41: documentation-only; remains open and unmerged pending final Chat 00 acceptance and release governance.
- Phase 1 implementation: not started; no runtime implementation or deployment is authorized yet.
- Cloudflare preview: previously reported failed for PR #41 commit `86898d7`. This is separate from GitHub Actions CI; no preview deployment is claimed.
- GitHub Actions push and pull-request runs on the original audit head passed, as confirmed by Chat 00.

## Ownership — WS-03
Chat 03 owns:
- Intelligence Gateway backend integration and orchestration.
- Model adapter abstraction/policy integration, reusing `backend/app/llm.py`.
- Intelligence context assembly.
- Memory and retrieval integration, provenance, consent/deletion behavior within AI scope.
- Registered-capability orchestration integration; not the global capability policy registry.
- AI-specific evaluation, adversarial security regression tests, documentation and tests.

Chat 03 does not own:
- 3D renderer/avatar/assets/animation/visemes (Chat 01).
- Landing UI, frontend state presentation or microphone controls (Chat 02).
- STT/TTS/VAD/audio transport/speech lifecycle (Chat 04).
- Capability-card presentation (Chat 05).
- Guest identity/authentication core/session issuance (Chat 06).
- Global contracts, central gateway route registration, protected cross-workstream files, final integration or release acceptance (Chat 00 / Chat 07 as allocated).

Shared schemas/events are proposed through Chat 00 and coordinated with affected workstream owners before implementation.

## Approved architecture decisions
- One backend-owned, versioned Intelligence Gateway; reuse `backend/app/llm.py` behind an adapter protocol.
- The gateway coordinates actor/conversation resolution, validation, correlation, policy, authorized context/provenance, model invocation, task lifecycle, approvals, events, verification, errors and deterministic fallback signalling.
- `backend/app/agent_runtime.py` owns registered-capability execution and server-side authorization.
- Legacy mission workflow remains a compatible planning surface during incremental convergence; no second independent authorization/execution system; do not remove legacy behavior before parity tests.
- Model output and retrieved content remain untrusted; only backend permission checks authorize capabilities.
- Principal-owned memory; conversation-derived extraction is explicit opt-in, visible and revocable. Guests have no private memory or durable memory writes.
- Retrieval results preserve actor-visible source/document/chunk provenance. Consent is purpose-specific, auditable and revocable. Deletion invalidates source/derived data, indexes, caches and summaries under documented retention rules; no unsupported instant physical-erasure claim.
- No automatic provider failover until privacy, residency, retryability, suitability and failure semantics are defined.

## Phase 1 authorization and dependency
Approved branch: `feat/landing-ws03-intelligence-gateway`  
Required base: accepted Phase 2 contract baseline branch `docs/landing-phase2-contracts`, version `v1.0.0`.  
Incorporate subsequent accepted governance changes only as Chat 00 directs. Declare dependency PRs. Do not branch from `main` or unrelated workstream branches while the contract stack is unmerged.

## Acceptance evidence
- Phase 0 audit baseline: `main` commit `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`.
- Original audit head: `86898d7b041765b32c849bf0e72ff09a4ac1806f`.
- Chat 00 architecture decision: PR #41 comment `7724188966`.
- GitHub Actions push run #1618 and pull-request run #1619 passed on the original audit head, as confirmed by Chat 00.
- This record describes governance/status only; it does not certify runtime security, production readiness, preview deployment, merge or Phase 1 implementation.