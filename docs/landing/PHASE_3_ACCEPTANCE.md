# Phase 3 — Repository/Git Governance Acceptance

**Status:** IN PROGRESS — ADMINISTRATOR ACTION REQUIRED  
**Branch:** `docs/landing-phase3-git-governance`  
**Head:** `f9980154e566e86344dfd01422aa271419c08a90`  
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
| Exact-head Phase 3 CI | Push run `49467379510`, head `f9980154e566e86344dfd01422aa271419c08a90` | PASS |
| Enforce and verify main branch rules/ruleset | Administrator-side GitHub Settings evidence | BLOCKED — current branch metadata previously reported `protected:false`; branch-protection API read returned 403 |
| Establish verified reviewer identities / CODEOWNERS decision | Repository administrator/owner decision | BLOCKED — no distinct verified workstream reviewer identities supplied |
| Chat 00 final governance review | This acceptance record | PENDING external controls |

## Required administrator-side settings

On `main`, enable and verify:
- Pull request required before merge.
- Required status checks for applicable CI jobs.
- Conversation resolution required.
- Force-push and branch deletion restrictions.
- Up-to-date branch or merge-queue requirement.
- Explicit bypass policy limited to documented emergency administration.

If using rulesets rather than classic branch protection, verify the effective ruleset applies to `main`. Record rule names and administrator-provided evidence here. Documentation alone is not enforcement.

## Acceptance checklist

- [x] Repository state and current landing PR/branch topology audited.
- [x] Branch naming and base/dependency policy documented.
- [x] File ownership and protected shared surfaces assigned.
- [x] Existing reusable components registered; duplication constraints recorded.
- [x] PR template extended for ownership, contract conformance and exact-head evidence.
- [x] Exact-head Phase 3 push CI passed.
- [ ] Administrator enables and verifies required branch protection/ruleset settings.
- [ ] Reviewer identity and CODEOWNERS enforcement decision recorded.
- [ ] Chat 00 performs final Phase 3 governance review after external controls are evidenced.

**Phase 3 is not accepted yet.** All repository-controlled deliverables and exact-head CI are complete. The remaining gates require repository-administrator authority/evidence that the current GitHub integration does not expose. No merge to `main` has been performed or authorized.
