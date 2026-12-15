# Landing Branch and Pull Request Governance

**Phase:** 3 — Repository/Git Governance  
**Applies to:** Living Intelligence Landing and its seven implementation workstreams  
**Contract baseline:** v1.0.0 from Phase 2

## 1. Non-negotiable repository rules

1. `main` is the stable Companion OS integration branch. No workstream commits directly to `main`.
2. Every change is made on a named feature, fix, test or documentation branch and delivered through a pull request.
3. One PR has one accountable workstream and one primary implementation owner. Cross-workstream changes require explicit coordination and a file-ownership exception recorded in the PR.
4. Do not duplicate an existing Companion OS service, component, renderer, API client, authentication flow or data model. Search the component registry and source tree first.
5. Every landing runtime PR pins shared contract version `1.0.0` and adds conformance tests for the contracts it consumes.
6. No secrets, master credentials, provider keys, private user data, local environment files or generated runtime state may be committed.
7. Do not merge any landing phase/workstream PR until the complete landing implementation has passed the final integration and release acceptance gates, as explicitly requested by the project owner.
8. Do not force-push, rebase shared published branches or retarget an existing PR without coordination and a documented reason.

## 2. Canonical branch names

Use lowercase kebab-case and include the workstream or phase identifier.

| Change | Pattern | Example |
|---|---|---|
| Master phase documentation | `docs/landing-phase<N>-<topic>` | `docs/landing-phase3-git-governance` |
| Workstream feature | `feat/landing-ws<NN>-<topic>` | `feat/landing-ws02-conversation-shell` |
| Workstream fix | `fix/landing-ws<NN>-<topic>` | `fix/landing-ws06-guest-expiry` |
| Workstream tests | `test/landing-ws<NN>-<topic>` | `test/landing-ws07-event-replay` |
| Shared documentation | `docs/landing-<topic>` | `docs/landing-api-guidance` |

Existing branch names that do not match this convention are legacy branches. They remain valid until their PRs are closed or integrated; do not rename them in place.

## 3. Branch base and dependency policy

- Master-control phase branches are sequentially stacked: Phase 1 on Phase 0, Phase 2 on Phase 1, Phase 3 on Phase 2, unless a documented dependency requires another base.
- A workstream branch starts from the latest accepted landing contract baseline (currently the Phase 2 contract head) unless its work is explicitly independent and its PR states why.
- A workstream PR that depends on another unmerged workstream PR must target that dependency branch and identify the parent PR. It must not pretend the dependency is already in `main`.
- Independent workstream PRs target the current shared landing integration base and must not silently absorb unrelated branch histories.
- Before final integration, Chat 00 prepares a merge order from the dependency graph, checks ancestry/conflicts, retargets stacked PRs as their parents are integrated, and reruns required checks on the resulting exact heads.
- A PR base must never be changed merely to make the PR appear mergeable.

## 4. Required PR metadata

Every landing PR must declare:

- Workstream/phase ID and accountable owner chat.
- Exact scope and owned files/components.
- Explicit out-of-scope areas.
- Parent/dependency PRs and intended base branch.
- Phase 2 contract version and schemas consumed (for runtime changes).
- Reuse of existing components/services and any approved extension point.
- Security, identity, ownership, guest and autonomy implications.
- Tests/commands executed, exact commit SHA and CI run links.
- Known gaps, unverified behavior and external acceptance still required.

The repository PR template is extended to enforce these fields.

## 5. PR lifecycle and review gates

1. **Draft:** scope and implementation are in progress; no acceptance claim.
2. **Ready for review:** scope is complete, self-review done, tests run, evidence attached, and no known blocking issue is hidden.
3. **Review:** verify ownership, contract conformance, security, regression impact, test evidence and dependency order.
4. **Revision:** address each blocking comment; rerun affected tests and exact-head CI.
5. **Accepted:** workstream acceptance criteria are met and recorded by Chat 00; this is not a merge.
6. **Integration-ready:** all dependencies are accepted, conflict-free and CI-green on the exact proposed integration head.
7. **Merge authorization:** only the final project integration/release gate permits merging; no phase-level PR merges early.

A PR being open, ready-for-review, mergeable or CI-green is not equivalent to acceptance.

## 6. Required CI policy

- Required checks must run against the exact PR head SHA, not a nearby earlier commit.
- Frontend build and browser acceptance run for frontend/landing changes.
- Backend tests and migration suites run for backend/API/data changes.
- Contract validator runs whenever shared contracts or schema/tooling change.
- Security-sensitive changes additionally run relevant authorization, ownership, tenant-isolation and secret-scanning checks.
- A failed, cancelled, skipped or still-running required check is not a pass.
- Preview/deployment checks are reported separately from code CI. No preview URL or deployment success may be claimed without evidence.
- Any commit pushed after a successful run invalidates that run as evidence for the new head.

## 7. Conflict and shared-file protocol

- Each file has one primary owner in `FILE_OWNERSHIP.md`.
- A PR may change another workstream's file only with that owner's explicit coordination and Chat 00 approval recorded in the PR.
- Shared files are changed in a dedicated integration PR or a clearly scoped owner-led PR; do not let multiple workstreams independently edit them.
- Resolve conflicts semantically, not by blindly choosing one side. Preserve existing Companion OS behavior and tests.
- Contract changes require a versioned change proposal and updates to normative schemas, examples, validator and conformance tests.

## 8. Final integration order

The final integration sequence is dependency-driven, not simply PR-number order:

1. Accepted master governance and shared contracts.
2. Shared frontend foundation and public route shell.
3. 3D Companion, AI/orchestration, voice and capability-card adapters/UI according to dependency graph.
4. Guest/auth implementation and server-enforced policy.
5. Integration/QA conformance, end-to-end, accessibility, security and regression acceptance.
6. Final exact-head CI and release/deployment gates.
7. Owner-authorized merge sequence into `main`.

The seven workstreams may develop in parallel only within their assigned ownership boundaries. No merge is authorized by this document.

## 9. GitHub enforcement

The following repository settings are required on `main`:

- Require pull requests before merging.
- Require all applicable status checks to pass.
- Require branches to be up to date before merging, or use an equivalent merge-queue policy.
- Require conversation resolution.
- Block force pushes and branch deletion.
- Require linear history only if compatible with the chosen final merge strategy.
- Restrict bypass permissions to the repository owner/admin and document any emergency bypass.
- Apply equivalent rules to landing integration branches if they are used as shared protected bases.

The current GitHub integration could not read branch protection (403) and cannot prove these settings are enabled. Repository administrator must inspect Settings → Branches / Rulesets and record a screenshot or exported settings evidence before Phase 3 can be accepted. Do not claim enforcement until verified.

## 10. No-merge project policy

All landing phase and workstream PRs remain open/unmerged during implementation. Final merge happens only after all workstreams are implemented, integrated, tested and accepted. Phase acceptance records readiness of its deliverables; it does not authorize merging.
