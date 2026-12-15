# Capability Card System — Current State

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

## Observed state

- No complete public capability-card system is established on the audited `main` baseline.
- Existing authenticated workspace surfaces include the agent execution console, Knowledge Library, Project Forge, Creator Studio and other capability modules.
- Existing navigation is not a canonical public capability catalogue.
- Chat 03 PR #44 keeps capability projection empty/fail-closed until the shared registry/invocation seam is agreed.
- No unified card metadata, category taxonomy, public visibility policy, guest eligibility field set, or unified status projection is confirmed.
- Chat 02 owns the visual design system; Chat 05 owns the capability-specific information architecture and presentation behavior.

## Required card model (target, not yet implemented)

A card should be a projection of approved metadata, not an executable definition.

| Field | Purpose | Default / safety |
|---|---|---|
| `id` | Stable public presentation identifier | Opaque, non-secret |
| `title`, `summary` | Human-readable capability description | Evidence-backed; no unsupported claims |
| `category`, `tags` | Browse/search taxonomy | Controlled vocabulary |
| `maturity` | Implemented/integrated/tested/public states | Unknown is not ready |
| `visibility` | Public/authenticated/internal | Fail closed |
| `access_requirement` | Guest/authenticated/role/consent | Enforced server-side by Chat 06 |
| `preview` | Whether safe preview exists | False unless explicitly provided |
| `availability` | Available/limited/unavailable | Backend-derived, never inferred by UI |
| `status_projection` | Optional real task/plan state | Persisted source and timestamp required |
| `intent_hints` | Recommendation relevance hints | Ranking only; never authorization |
| `route` | Existing destination | Must resolve to an existing approved route |

The target model is a Chat 05 presentation contract proposal only. It does not replace Chat 00's canonical registry or Chat 03's execution projection.

## Interaction states

- Browse: open category or ecosystem explorer.
- Recommended: highlight a subset without removing other eligible cards.
- Preview: show safe read-only information only.
- Sign-in required: route to Chat 06-approved authentication transition.
- Unavailable: explain unavailability without offering a broken action.
- Confirmation required: display confirmation before existing action; backend confirmation remains authoritative.
- Loading/error/empty: accessible and non-deceptive; no simulated agent progress.

## Accessibility and responsive expectations

Semantic headings and buttons/links; keyboard-operable filters; visible focus; announced result counts; reduced-motion support; no color-only status; responsive card grid; deterministic empty and error states. Detailed implementation belongs to the later phases.
