# Phase 3 — Repository/Git Governance Acceptance

**Status:** IN PROGRESS — ADMINISTRATOR ACTION REQUIRED  
**Branch:** `docs/landing-phase3-git-governance`  
**Head:** `647a5e9caf1e71446f7b638c7444d1d346c0e127` (current PR head; supersedes earlier audit head)  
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
| Current PR and exact-head CI | PR #43; run `49475050818` on `647a5e9caf1e71446f7b638c7444d1d346c0e127` | PASS — frontend-build and backend-tests |
| Cloudflare Workers check | Current PR head check | FAILURE — recorded separately; no deployment claimed |
| Main branch protection/ruleset | Fresh branch metadata and ruleset read | BLOCKED — `main.protected=false`; no rulesets found; branch-protection API read returns 403 |
| Reviewer/CODEOWNERS policy | Chat 00 decision below | POLICY DECIDED; actual reviewer accounts/enforcement require administrator setup |
| Chat 00 final governance review | This record | PENDING administrator enforcement evidence |

## Required administrator-side settings

On `main`, enable and verify:
- Pull request required before merge.
- Required status checks for applicable CI jobs.
- Conversation resolution required.
- Force-push and branch deletion restrictions.
- Up-to-date branch or merge-queue requirement.
- Explicit bypass policy limited to documented emergency administration.

If using rulesets rather than classic branch protection, verify the effective ruleset applies to `main`. Record rule names and administrator-provided evidence here. Documentation alone is not enforcement.

## Chat 00 reviewer/CODEOWNERS decision

**Decision:** Do not add a speculative `CODEOWNERS` file or invent GitHub usernames for the seven logical workstream chats. Repository evidence does not establish distinct GitHub identities for those workstream owners.

Until the administrator supplies and verifies reviewer accounts:
- Require an independent human reviewer for each landing PR.
- The PR author must not approve their own PR.
- Chat 00 architecture/acceptance review is not a substitute for a distinct GitHub review identity.
- Add `CODEOWNERS` only after real account/team identities and path ownership are verified.

This closes the policy-design question; it does not claim GitHub review enforcement or reviewer identities are configured.

## Acceptance checklist

- [x] Repository state and current landing PR/branch topology audited.
- [x] Branch naming and base/dependency policy documented.
- [x] File ownership and protected shared surfaces assigned.
- [x] Existing reusable components registered; duplication constraints recorded.
- [x] PR template extended for ownership, contract conformance and exact-head evidence.
- [x] Current PR head frontend and backend CI passed.
- [x] Reviewer/CODEOWNERS policy decision recorded without inventing identities.
- [ ] Administrator enables and verifies required main branch protection/ruleset settings.
- [ ] Administrator supplies/verifies distinct reviewer identities and configures independent review enforcement.
- [ ] Chat 00 performs final Phase 3 acceptance after external controls are evidenced.

## Current verification evidence

- Governance PR: https://github.com/DHRITII-AS11/companion-os/pull/43
- PR #43 is open, ready for review, and unmerged.
- Current PR head: `647a5e9caf1e71446f7b638c7444d1d346c0e127`.
- Exact-head GitHub Actions run `49475050818`: frontend-build SUCCESS; backend-tests SUCCESS.
- Cloudflare Workers check failed separately; it is not represented as a successful deployment.
- Fresh repository metadata reports `main.protected=false`; rulesets collection is empty. Branch-protection API read is forbidden to the connected integration.
- No merge to `main` has been performed or authorized.

**Phase 3 is not accepted yet.** All repository-controlled deliverables and current exact-head code CI are complete. Administrator-side enforcement and evidence remain required.