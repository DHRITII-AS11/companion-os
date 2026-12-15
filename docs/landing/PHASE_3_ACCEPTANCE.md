# Phase 3 — Repository/Git Governance Acceptance

**Status:** IN PROGRESS — BLOCKED ON MAIN BRANCH PROTECTION  
**Branch:** `docs/landing-phase3-git-governance`  
**Depends on:** Phase 2 shared contract baseline v1.0.0  
**Merge policy:** No landing PR merges until complete implementation and final integration acceptance.

## Deliverables

| Requirement | Evidence | Status |
|---|---|---|
| Audit current GitHub/repository governance | `PHASE_3_GOVERNANCE_AUDIT.md` | COMPLETE |
| Define canonical branch and PR lifecycle | `BRANCH_AND_PR_GOVERNANCE.md` | COMPLETE |
| Assign one primary owner per workstream/file family | `FILE_OWNERSHIP.md` | COMPLETE |
| Register existing components and approved extension boundaries | `COMPONENT_REGISTRY.md` | COMPLETE |
| Require workstream, base, dependency, contract and evidence metadata in PRs | `.github/PULL_REQUEST_TEMPLATE.md` | COMPLETE |
| Verify exact-head CI for Phase 3 branch | GitHub Actions run on final Phase 3 head | PENDING |
| Verify/enforce main branch rules or ruleset | Administrator evidence from GitHub Settings | BLOCKED — API access returned 403 |
| Establish verified distinct GitHub reviewer identities / CODEOWNERS | Repository administrator/owner decision | BLOCKED — no distinct verified workstream reviewer identities supplied |

## Required administrator-side settings

On `main`, enable and verify:
- Pull request required before merge.
- Required status checks for applicable CI jobs.
- Conversation resolution required.
- Force-push and branch deletion restrictions.
- Up-to-date branch or merge-queue requirement.
- Explicit bypass policy limited to documented emergency administration.

If the repository is using rulesets rather than classic branch protection, verify the effective ruleset applies to `main`. Record the rule names and evidence in this file after verification. Do not claim enforcement based on documentation alone.

## Acceptance checklist

- [x] Repository state and current landing PR/branch topology audited.
- [x] Branch naming and base/dependency policy documented.
- [x] File ownership and protected shared surfaces assigned.
- [x] Existing reusable components registered; duplication constraints recorded.
- [x] PR template extended for ownership, contract conformance and exact-head evidence.
- [ ] Exact-head Phase 3 CI passes.
- [ ] Administrator enables and verifies required branch protection/ruleset settings. Current GitHub branch metadata reports `main.protected=false`.
- [ ] Reviewer identity and CODEOWNERS enforcement decision recorded.
- [ ] Chat 00 performs final Phase 3 governance review.

**Phase 3 is not accepted yet.** The governance artifacts are pushed on the dedicated branch. Main is confirmed unprotected (`protected:false`), so the most important enforcement control is currently missing. Final exact-head CI and an administrator-enabled/verified ruleset remain outstanding. No merge to `main` has been performed or authorized.
