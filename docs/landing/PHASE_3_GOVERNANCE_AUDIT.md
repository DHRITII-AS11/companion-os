# Phase 3 — Repository and Git Governance Audit

**Phase:** 3 — Repository/Git Governance  
**Baseline reviewed:** 2026-12-15  
**Repository:** `DHRITII-AS11/companion-os`  
**Default branch:** `main`  
**Audit scope:** GitHub repository metadata, visible branches/PRs, existing contribution template and landing workstream branch topology.

## 1. Verified repository settings

| Setting | Observed value | Governance implication |
|---|---|---|
| Visibility | Public | Never commit credentials, private user data or operational secrets. |
| Default branch | `main` | Keep as stable integration baseline; do not use it for work-in-progress commits. |
| Squash merge | Enabled | Preferred final integration strategy for self-contained workstream PRs. |
| Merge commit | Enabled | Available but not the default recommendation. |
| Rebase merge | Enabled | Available; avoid rewriting published shared workstream history without coordination. |
| Auto-merge | Disabled | Final integration remains an explicit human-controlled action. |
| Delete branch on merge | Disabled | Branch cleanup must be deliberate; retain evidence branches until release acceptance. |
| Allow update branch | Disabled | Resolve base drift explicitly and rerun CI rather than relying on automatic branch mutation. |
| PR template | Present | Existing template lacked mandatory workstream/ownership/contract/base-branch declarations. |
| `.github/CODEOWNERS` | Not present on audited base | Path-level GitHub review routing is not configured in the repository. |
| Main branch protection | `protected:false` on the GitHub branch object | Main is currently not protected. The dedicated protection endpoint returned 403, so detailed ruleset configuration cannot be inspected. This is a confirmed governance gap. |

## 2. Current landing branch and PR topology

The following open landing-related PRs were observed during this audit:

| PR | Head branch | Base branch | Scope | Governance note |
|---:|---|---|---|---|
| #34 | `docs/landing-phase0-audit` | `main` | Master Phase 0 audit | Historical phase branch; keep unmerged until final integration window. |
| #36 | `docs/landing-phase1-architecture` | `main` | Master Phase 1 architecture | Phase 1 accepted; Phase 2 and later are stacked on it. |
| #38 | `feat/landing-phase1-design-system` | `main` | Landing design system | Existing workstream PR; its base predates the Phase 2 contract branch. |
| #39 | `docs/landing-phase2-contracts` | `docs/landing-phase1-architecture` | Phase 2 shared contracts | Accepted baseline; Phase 3 is stacked on its head. |
| #40 | `feat/landing-phase2-architecture` | `feat/landing-phase1-design-system` | Public landing application architecture | Stacked on PR #38; keep its dependency explicit. |
| #35, #37 | WS-01 audit and architecture branches | `main` | 3D Companion | Separate workstream evidence; must conform to shared contracts. |

Other open platform PRs include security/auth, Android, hosting and legacy auth lineages. They are not automatically part of the landing implementation and must not be pulled into the landing stack without an explicit dependency and conflict review.

## 3. Findings and risks

1. The repository has an existing PR template, but no landing-specific workstream ownership and contract-conformance fields.
2. No CODEOWNERS file was found on the audited base. A valid reviewer identity/team for each ChatGPT workstream is not available; do not invent GitHub usernames or assign a chat label as a GitHub reviewer.
3. The GitHub branch object reports `main.protected=false`. Main has no active classic branch protection indicator. The integration cannot administer branch rules or inspect the detailed protection endpoint; an administrator must enable a ruleset/classic protection and provide verification.
4. Existing landing branches use more than one naming/base-branch pattern. These are recorded as legacy exceptions; do not mass-retarget or rewrite open PRs during this phase.
5. Landing workstreams have overlapping touchpoints in routing, API transport, auth, 3D state and CI. Shared files need explicit single-PR ownership and integration coordination.
6. The owner requested that phase/workstream PRs remain unmerged until the full landing implementation is complete. This is the governing integration constraint.

## 4. Actions in Phase 3

- Publish canonical branch naming, PR lifecycle and dependency rules.
- Assign one accountable workstream owner per component/file family.
- Register reusable components and protected shared integration surfaces.
- Extend the PR template with workstream, ownership, contract, dependency and evidence requirements.
- Record repository settings that require administrator-side verification.

## 5. Explicitly not changed

- No merge to `main`.
- No branch deletion, retargeting or history rewrite.
- No application code, API runtime, database migration, deployment or secret changes.
- No GitHub branch protection/ruleset setting was changed; current integration cannot verify or administer that endpoint.
- No CODEOWNERS reviewer was invented.

## 6. Phase 3 acceptance boundary

Phase 3 can be accepted only when the ownership registry, branch/PR policy, component registry and PR template are internally consistent; the governance docs are pushed; required CI passes; and repository administrators verify the required main-branch rules. Until the branch-protection state is verified and enforced, Phase 3 remains in progress.
