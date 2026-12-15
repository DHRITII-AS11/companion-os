# Chat 07 — Phase 1 Integration Architecture and Dependency Map

**Workstream:** WS-07 — Integration and QA  
**Phase:** 1 — Integration architecture and dependency mapping  
**Status:** IMPLEMENTATION IN PROGRESS — provisional technical map; no integration or release authorization implied  
**Contract baseline:** Landing v1.0.0  
**Branch:** `feat/chat07-phase1-integration-architecture`  
**Base:** `ec79aa2f3a260817c9653ef778bb59c36e04f442` (Phase 4 charter PR #46 head)  
**Owned paths:** `tests/landing/**`, `frontend/tests/landing/**`

## 1. Purpose and boundaries

This document defines the test/integration architecture for WS-07 using the accepted Phase 1 architecture, frozen Phase 2 v1.0.0 contracts, Phase 4 workstream charters, and the repository's observed PR/branch topology.

WS-07 owns cross-workstream conformance tests, integration fixtures, end-to-end scenarios, regression and release evidence. WS-07 does **not** implement production modules owned by WS-01 through WS-06, change shared API contracts, mount central routes, retarget/merge producer PRs, or authorize production release.

The dependency graph below is a technical sequencing map for test readiness. It does not replace Chat 00's formal Phase 5 integration plan or Phase 4 owner acknowledgements.

## 2. Source baselines and invariants

| Source | Baseline / evidence | QA consequence |
|---|---|---|
| Phase 1 architecture | `docs/landing/ARCHITECTURE.md`, architecture baseline `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` | Landing is a separate presentation surface; backend owns identity, policy, task state and execution authority. |
| Phase 2 contracts | `docs/landing/CONTRACT_REVIEW.md`, v1.0.0 accepted/frozen | Pin schema and event fixtures to v1.0.0; incompatibility is a versioned change request, not a local test workaround. |
| API contract | `docs/landing/API_CONTRACTS.md` | Assert envelopes, status/error semantics, ownership, idempotency, replay and reconciliation. |
| Capability/policy | `docs/landing/CAPABILITY_AND_POLICY_CONTRACTS.md` | Discovery is not authorization; unknown/unavailable/mismatched capability fails closed; approval is exact-plan-bound and one-time. |
| Identity/audit | `docs/landing/IDENTITY_AND_AUDIT_CONTRACTS.md` | Actor is server-resolved; guest and principal scopes are distinct; ownership checks apply to every nested resource. |
| Model/retrieval | `docs/landing/MODEL_AND_RETRIEVAL_CONTRACTS.md` | Model output is proposal data; authorization filtering occurs before retrieval content enters context. |
| Frontend state | `docs/landing/FRONTEND_STATE_MACHINE.md` | UI is a projection of server state; ordered event reducer and snapshot/replay recovery are tested. |
| Phase 4 charter/register | PR #46 head `ec79aa2f3a260817c9653ef778bb59c36e04f442` | Test only through WS-07 owned paths; producer code remains with its owner. |

## 3. Producer/consumer dependency graph

The arrows mean "consumer needs a testable producer interface or slice"; they do not mean a producer PR is accepted or mergeable.

```text
Phase 1 architecture + Phase 2 v1.0.0 contracts
                    |
           Chat 00 gateway / route
                    |
      +-------------+-------------------+
      |             |                   |
   WS-06          WS-03               WS-04
 identity/      intelligence/         voice/
 actor context  task/event runtime    speech lifecycle
      |             |                   |
      +-------> WS-05 capability <------+
      |          registry UI metadata
      |             |
      +-------------+-------------------+
                    |
          WS-02 landing UI shell
                    |
          WS-01 companion projection
                    |
              WS-07 integration
                    |
        contract + backend + browser E2E
```

The diagram is intentionally conservative: WS-01 and WS-02 can develop isolated surfaces, but end-to-end task/voice/capability flows require real producer interfaces. The exact route mounting and final branch ancestry are reserved for Chat 00's Phase 5 reconciliation.

## 4. Workstream dependency and integration matrix

| Workstream | Owner | Producer output WS-07 consumes | Hard prerequisite for cross-workstream E2E | Ownership / collision guard | Current evidence at mapping |
|---|---|---|---|---|---|
| WS-01 | Chat 01 | Typed companion state/presentation adapter, model/asset loading and lifecycle | Contract-compatible state adapter and deterministic renderer fallback | Do not modify `Companion3D.tsx`, Blender pipeline or avatar lifecycle from WS-07 | PR #37 changes shared `Companion3D.tsx` and CI workflow; runtime/device evidence remains outstanding per workstream records. |
| WS-02 | Chat 02 | Landing shell, design system, interaction/state presentation | Route/shell plus real task/session integration points | No capability registry, voice adapter, actor policy or task transport in WS-07 | PRs #38/#40/#42 overlap shared landing/style surfaces; PR #48 acknowledges owned paths and producer boundaries. |
| WS-03 | Chat 03 | Gateway/orchestration, task/conversation/event API, model and retrieval adapters | Server-owned task snapshot, actor-scoped retrieval and event replay | No parallel model client, task API, event authority or tool executor in WS-07 | PR #44 is open/draft; central route/registry seam and capability exposure remain gated; empty capability projection is not proof of registry readiness. |
| WS-04 | Chat 04 | Speech recognition, multilingual processing, voice lifecycle and typed events | Real adapter plus UI bridge and browser permission/fallback behavior | Exclusive owner of speech recognition and voice lifecycle; never add a duplicate adapter | Runtime branch `feat/chat04-phase2-voice-runtime`, reported head `f158c1e06483b91ad1fb739b7def4fd9022ed067`; UI wiring/device acceptance pending in register. |
| WS-05 | Chat 05 | Trusted capability metadata and card view-model/status | Registry-backed metadata, schema and availability/eligibility states | No client-side authorization or invented cards; WS-07 only asserts projection behavior | No dedicated branch/PR identified in Phase 4 register at mapping time. |
| WS-06 | Chat 06 | Guest/principal session issuance and server actor/ownership enforcement | Distinct guest credential, expiry/revocation, principal actor and negative authorization behavior | No changes to principal auth core or session implementation in WS-07 | No dedicated branch/PR identified in Phase 4 register at mapping time. |
| WS-07 | Chat 07 | Contract fixtures, conformance, integration and acceptance suites | Testable slices from WS-01–06 and Chat 00 route/dependency map | Owned paths only: `tests/landing/**`, `frontend/tests/landing/**` | This branch is the first WS-07 implementation branch; no QA PR was mapped previously. |

## 5. Dependency tiers and sequencing

### Tier A — contract/static foundation (can be implemented now)
- Load and validate the v1.0.0 normative schema inventory.
- Build fixture inventory for request/response envelopes, task/step states, events, actor/session, capability metadata, policy decisions, approvals and audit records.
- Define shared conformance assertions without importing producer implementation internals.
- Establish test naming, deterministic fixture generation and negative-case taxonomy.

### Tier B — producer unit/adapter conformance (as slices become available)
- WS-03: request validation, actor-scoped retrieval, task lifecycle, idempotency, event sequence/replay, cancellation and reconciliation.
- WS-06: actor resolution, guest isolation, expiry/revocation, nested-resource ownership and principal token boundary.
- WS-05: schema-safe capability projection, stale metadata, disabled/unavailable states and no client-authoritative permission.
- WS-04: permission denial/revocation, partial/final transcript events, interruption, locale fallback and unsupported-browser handling.
- WS-01: renderer state mapping, reduced motion, asset failure fallback, disposal and viseme event contract.
- WS-02: UI state mapping, keyboard/focus, responsive and accessible status parity.

### Tier C — cross-workstream end-to-end (requires all relevant producer slices)
1. Guest A0 public conversation, with no private retrieval or mutation.
2. Authenticated principal A1 request, with actor-scoped retrieval and no cross-principal disclosure.
3. Task admission with idempotency, authoritative snapshot, ordered event stream, reconnect and replay.
4. Capability discovery whose visible metadata does not grant execution; policy denies unknown/unavailable capabilities.
5. A2/A3 approval lifecycle bound to actor/task/step/plan revision/capability version/argument and target digests/expiry; single-use consumption and invalidation on plan change.
6. Voice permission grant/deny/revoke, multilingual transcript lifecycle and response-turn synchronization.
7. Companion/UI projection of real task/voice state without fabricating success or permissions.
8. Partial failure, timeout with unknown side-effect outcome, reconciliation and safe retry.
9. Existing authenticated workspace route regression.

## 6. Conformance suite architecture

| Suite | Proposed location | Primary assertions |
|---|---|---|
| Schema inventory and fixture validation | `tests/landing/contracts/` | All normative schemas parse; schema version and references are pinned; valid/invalid fixtures behave as expected. |
| API envelope and lifecycle | `tests/landing/api/` | Envelope/error codes, validation, idempotency, state transitions, 401/403/404/409/429/5xx semantics. |
| Identity and ownership | `tests/landing/security/` | Actor cannot be body-overridden; guest/principal separation; parent/child ownership; no existence oracle. |
| Capability and approval | `tests/landing/policy/` | Discovery != authorization; fail-closed decisions; exact digest binding; expiry, replay and transactional consumption. |
| Model and retrieval | `tests/landing/intelligence/` | Schema rejection; untrusted model output; actor filtering before context assembly; citation allowlist; prompt injection treated as data. |
| Event stream and reducer | `tests/landing/events/` and `frontend/tests/landing/events/` | Monotonic sequence, duplicate suppression, gap detection, snapshot/replay, unknown event/version handling. |
| Voice contract | `frontend/tests/landing/voice/` | Typed event lifecycle, permissions, interruption, locale and fallback; uses WS-04 adapter, does not reimplement it. |
| Companion/UI projection | `frontend/tests/landing/presentation/` | State projection, accessible text parity, reduced motion, no client-authoritative status. |
| Cross-workstream E2E | `frontend/tests/landing/e2e/` | Real guest/principal task lifecycle, voice, capability and recovery flows against backend runtime. |
| Regression | `frontend/tests/landing/regression/` | Existing workspace routes and shared app behavior remain unchanged. |

The suite directories are a target layout. Tests will be added incrementally when their runtime dependencies are available; empty directories or mocked producer behavior will not be counted as acceptance evidence.

## 7. Required negative/security test classes

- Client attempts to set `actor`, `owner_id`, `principal_id`, `role`, `access_tier`, permission or policy outcome.
- Guest attempts private memory/retrieval, principal resource access, mutation, approval or account conversion.
- Principal A accesses principal B's conversation/task/step/approval/event/evidence/retrieval child identifier.
- Child resource ID is valid but parent belongs to another actor.
- Unknown capability, stale capability version, disabled feature flag, missing permission or policy outage.
- Approval replay, expired approval, changed plan revision, changed arguments/target, sibling-step substitution and concurrent double consumption.
- Event replay with duplicate, gap, out-of-order, unknown event and stale terminal status.
- Provider prompt injection, malformed/oversized model output, unauthorized retrieval chunk and fabricated evidence/action claims.
- Token expiry/revocation, rate limit, stream disconnect and timeout after a possible side effect.
- Audio permission denial/revocation, unsupported recognition API and transcript leakage across sessions.

No test may pass solely because a mock returns an expected answer when the requirement is to prove backend enforcement, real adapter behavior or browser/device behavior.

## 8. Branch topology and integration risks

Observed ancestry is deliberately not flattened in this phase:
- PR #46 is open and unmerged; this WS-07 branch is based on its exact head `ec79aa2f3a260817c9653ef778bb59c36e04f442`.
- PR #39 is the accepted v1.0.0 contract publication lineage, but is stacked on the Phase 1 architecture branch; contract conformance must pin the published baseline without retargeting it.
- PR #44 is open/draft and has producer-side route/registry integration gates.
- PRs #38/#40/#42 have overlapping landing/style integration surfaces and require Chat 00 sequencing.
- PR #37 touches shared `Companion3D.tsx` and CI workflow; no WS-07 edits to those paths.
- WS-04 runtime branch has no mapped PR number in the register.
- WS-05 and WS-06 have no mapped implementation branches/PRs in the register.

No PR was merged, retargeted or rebased by this workstream. Do not create a synthetic green end-to-end result by substituting mocks for missing producers.

## 8A. Exact PR head/base snapshot (2026-12-15)

The following values were fetched directly from GitHub PR metadata during Phase 1. They are a point-in-time snapshot and must be re-fetched before any merge or integration operation.

| PR | Workstream | Base branch @ SHA | Head branch @ SHA | State | Integration implication |
|---|---|---|---|---|---|
| #37 | WS-01 | `docs/landing-phase2-contracts` @ `3632a55ceac6a88bedc436af09754bc01b23c719` | `feat/ws01-phase1-3d-technology-architecture` @ `43389d7712d6e6d07060bd12caad2aef5f003251` | Open, non-draft | Stacked on the Phase 2 contracts branch; touches shared renderer/CI surfaces per register. |
| #38 | WS-02 | `main` @ `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` | `feat/landing-phase1-design-system` @ `26a40226e9f77d83af520871d406b8fc769069b0` | Open, non-draft | Independent main-based design-system lineage. |
| #39 | Chat 00 | `docs/landing-phase1-architecture` @ `7cb3d5d53858a121518790c09cfb4f8a0ed5e77d` | `docs/landing-phase2-contracts` @ `3632a55ceac6a88bedc436af09754bc01b23c719` | Open, non-draft | Publishes the v1.0.0 contracts; producer branches #37/#44/#47 use this contracts head as base. |
| #40 | WS-02 | `feat/landing-phase1-design-system` @ `26a40226e9f77d83af520871d406b8fc769069b0` | `feat/landing-phase2-architecture` @ `42b2e1f80dcdaca8f4a3fb68aee272d06ab06f8d` | Open, draft | Stacked on #38; must preserve ancestry. |
| #42 | WS-02 | `feat/landing-phase2-architecture` @ `42b2e1f80dcdaca8f4a3fb68aee272d06ab06f8d` | `feat/landing-phase3-hero-companion` @ `93134a01555e946bfc4452f6fb58b264eb573670` | Open, draft | Stacked on #40; must preserve ancestry. |
| #44 | WS-03 | `docs/landing-phase2-contracts` @ `3632a55ceac6a88bedc436af09754bc01b23c719` | `feat/landing-ws03-intelligence-gateway` @ `c0c93786c98c57773d723c6b618a71b52b8f844b` | Open, draft | Gateway implementation increment; route/registry integration remains gated in PR description. |
| #47 | WS-04 | `docs/landing-phase2-contracts` @ `3632a55ceac6a88bedc436af09754bc01b23c719` | `feat/chat04-phase2-voice-runtime` @ `c8bd64cb353573194591f2b32c30e48d4e2f0d6f` | Open, draft | Current PR mapping now exists; supersedes the earlier register note that no PR number was supplied. |
| #48 | WS-02 | `docs/landing-phase4-workstream-plans` @ `ec79aa2f3a260817c9653ef778bb59c36e04f442` | `feat/landing-ws02-phase4-ui-state` @ `6b5c703eb0fd0574cb44b4e08391136e1585cd28` | Open, non-draft | Charter acknowledgement; does not itself integrate runtime code. |

**Topology finding:** There is no single linear landing feature branch. The work is split across (a) the Chat 00 architecture/contracts lineage, (b) the WS-02 design-system → landing shell → hero stack, (c) WS-01/03/04 implementation branches based on the contracts head, and (d) Phase 4 charter/acknowledgement documentation. A future integration sequence must reconcile these ancestry chains explicitly; merging by PR number or date is unsafe.

**Correction to the earlier mapping note:** PR #47 now provides the Chat 04 voice-runtime PR mapping. Its current head is `c8bd64cb353573194591f2b32c30e48d4e2f0d6f`; the older reported implementation SHA `f158c1e06483b91ad1fb739b7def4fd9022ed067` must not be treated as the current PR head.

**CI evidence:** The combined-status lookup for this Chat 07 documentation commit returned an empty status list. This means no status entries were exposed by that endpoint; it is not a passing CI result. No test execution or green status is claimed for this documentation-only Phase 1 increment.

## 8B. Changed-file ownership and collision audit

Changed-file lists were fetched from GitHub for each mapped PR (not inferred from PR titles). Key collisions and boundaries:

| PR | Actual changed paths (grouped) | WS-07 handling |
|---|---|---|
| #37 WS-01 | `.github/workflows/daily-os-ci.yml`; `assets/blender/**`; `backend/app/character_studio/routes.py`; `frontend/src/components/CharacterStudio.tsx`; `frontend/src/components/Companion3D.tsx`; Playwright configs and `frontend/tests/e2e/ws01-companion-glb.spec.ts`; WS-01 docs | Shared renderer, Character Studio and CI workflow are protected integration surfaces. WS-07 adds only tests under its owned paths; no changes to existing WS-01 tests/config. |
| #38 WS-02 | `frontend/src/styles.css`; design-system doc | Global stylesheet collision; no WS-07 changes. |
| #40 WS-02 | `AppRouter.tsx`, `main.tsx`, `styles.css`, `LandingExperience.tsx`, landing-routing and platform smoke tests | Route/bootstrap/global CSS collision; no WS-07 changes. |
| #42 WS-02 | `LandingCompanionStage.tsx`, `LandingExperience.tsx`, `styles.css`, `frontend/wrangler.jsonc`, landing-routing tests | Landing hero/style/deployment config collision; no WS-07 changes. |
| #44 WS-03 | `backend/app/landing/**`, `backend/tests/test_landing_intelligence_gateway.py`, WS-03 docs | Backend route/store/gateway remain WS-03-owned; WS-07 will assert through public contracts and service boundaries. |
| #47 WS-04 | `frontend/src/chat04/speechLocale.ts`, `frontend/src/chat04/speechRecognition.ts`, voice E2E and backend tests, Chat04 docs | Speech recognition and lifecycle remain exclusive WS-04-owned; WS-07 tests must import/use that adapter, never fork it. |
| #48 WS-02 | Phase 4 register and WS-02 acknowledgement docs | Documentation mapping only; no runtime implementation. |

No paths from the WS-07 charter are modified by these producer PRs. Existing Playwright config and CI workflow changes are intentionally left untouched; adding WS-07 tests to CI is a later integration task after branch topology and exact test runner entrypoints are established.

## 8C. Contract source verification

The 12 normative schemas under `docs/landing/contracts/schemas/` were fetched individually from PR #39's exact head `3632a55ceac6a88bedc436af09754bc01b23c719`. Their exact blob SHAs and required top-level fields are pinned in `tests/landing/CONTRACT_FIXTURE_MANIFEST.md` (commit `cd743c51821721d555082ea734f6f3a6c5b6f0d0`).

The existing standard-library validator at `scripts/validate_landing_contracts.py` was inspected at blob `67339fc6e724b53888ee1c26b620b006397c8a5f`. It validates all 12 schema names, Draft 2020-12 declarations, top-level object/property structure, local-only references, required/property consistency, task status and event type cross-references, and required contract documents. WS-07 reuses this canonical validator rather than duplicating it.

## 8D. Formal Phase 5 dependency gate

The Phase 4 register at commit `4c438e5ac58e81316073b977686c7c5164f1b2db` explicitly states that Phase 5 is not authorized until all seven owner acknowledgements and outstanding mappings are reviewed by Chat 00. The register still records WS-01, WS-03, WS-04, WS-05, WS-06 and WS-07 acknowledgement items as pending (WS-02's acknowledgement is separately recorded by PR #48). Therefore a Chat 00-approved Phase 5 dependency plan does not yet exist in the inspected source baseline.

WS-07 has completed its own technical dependency map and records this formal master-plan gate. It will not fabricate Chat 00 acceptance, retarget producer PRs, or begin cross-branch runtime integration. This is a governance/integration activation constraint, not a gap in the WS-07 Phase 1 architecture deliverable.

## 9. Phase 1 exit criteria

- [x] Phase 1 architecture and Phase 2 v1.0.0 contract documents inspected.
- [x] Phase 4 charter and execution register inspected.
- [x] Producer/consumer dependencies and owned-path boundaries mapped.
- [x] Current PR/branch integration risks recorded without changing producer branches.
- [x] Test architecture, conformance suites and negative/security classes defined.
- [x] Exact PR heads/base ancestry for mapped PRs #37, #38, #39, #40, #42, #44, #47 and #48 captured; revalidation still required immediately before integration.
- [x] Chat 00 Phase 5 prerequisite and authorization gate verified from the Phase 4 register; formal plan does not yet exist and is explicitly recorded as a later integration gate.
- [x] All 12 normative v1.0.0 schema blob SHAs pinned to PR #39's exact head in the fixture manifest; producer runtime interfaces remain unaccepted and will be revalidated before integration.
- [x] Chat 07 Phase 1 architecture, actual changed-file audit, schema manifest and ownership safeguards committed and read-back verified; CI/test execution is not claimed.

**Phase 1 status: COMPLETE — WS-07 ARCHITECTURE DELIVERABLE.** The technical dependency map, exact PR topology, changed-file ownership audit, v1.0.0 schema manifest and conformance matrix are committed and read-back verified. This completion is limited to WS-07 Phase 1 architecture; it does not assert producer runtime acceptance, CI success, cross-workstream integration readiness or production authorization. Chat 00's Phase 5 gate remains a mandatory prerequisite before branch integration.
