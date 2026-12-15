# WS-07 Phase 4 — Wave E renderer interaction conformance

**Status: renderer/card adapter conformance implemented; full Landing task-to-voice composition remains incomplete.**

## Base and ownership

- Base: Chat 01 Phase 9 renderer candidate, PR #81 head `d999b4e3a43ea8c5e769ddefaf98895dca3189a0`.
- WS-07 additions are limited to `frontend/tests/e2e/**` and `tests/landing/**`.
- No Chat 01 renderer, Chat 05 capability UI, Chat 02 Landing shell, Chat 04 voice adapter, Chat 03 event producer, or Chat 00 composition code is modified.

## Implemented test coverage

`frontend/tests/e2e/chat07-companion-card-renderer-integration.spec.ts` drives the real Companion3D renderer mounted by the Character Studio application and exercises its delegated DOM adapter using the documented semantic card DOM contract:

- Pointer hover and pointer exit map to transient hover/idle presentation.
- Keyboard focus and blur map to focus/idle presentation.
- Explore activation maps to the selected presentation.
- Capability IDs are preserved in renderer diagnostics.
- Unavailable cards and malformed capability identifiers are ignored.
- Authoritative task state prevents card reactions from overriding active work.
- Voice activity cancels transient card presentation and restores it after voice activity ends.
- Reduced-motion preference suppresses card reactions.

The test inserts a minimal semantic DOM fixture rather than mounting Chat 05's React CapabilityExplorer. It therefore verifies the real renderer's DOM adapter and priority rules, but does **not** claim that the Chat 05 React card component is mounted in the public Landing shell or that a live trusted capability catalogue is composed.

## Verification

- Test file is committed on this branch.
- Exact-head Playwright execution is pending; no test pass count is claimed.
- The test uses the existing Playwright webServer configuration and the same Character Studio GLB fixture used by the producer's renderer acceptance test.
- Exact-head CI must be checked after the PR is opened.

## Remaining Phase 4 Wave E dependencies

- Chat 01 renderer PR #81 must be integrated into the same frontend lineage as Chat 02's public Landing stage.
- Chat 05's actual CapabilityExplorer must be mounted in that application with actor-filtered trusted capability metadata.
- Chat 03's authoritative task and voice presentation events must flow through Chat 00's composed backend and Chat 04's verified speech lifecycle into the same browser session.
- Full end-to-end assertions must cover task event → authoritative state projection → renderer/viseme output → voice lifecycle, including reconnect/reconciliation and cancellation.

This is a meaningful Wave E adapter-conformance increment, not Phase 4 completion. No approvals, merges or releases are performed.
