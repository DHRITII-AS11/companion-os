# Chat 05 — Capability Discovery Test Strategy

**Phase:** 14 — Testing  
**Status:** Browser-rendered component tests and pure adapter regression coverage added.

## Test layers

### Pure adapter and state tests

The capability-registry suite covers:
- Shared Landing v1.0.0 metadata validation and guest fail-closed behavior.
- Catalogue normalization and atomic rejection.
- Featured/category/all information architecture.
- Explorer reducer state transitions and selection boundaries.
- Intent validation and stable ranking.
- Details/preview projection and destination validation.
- Persisted status normalization and known-card-only merge.
- Guest audience validation.
- Explicit preference ranking.
- Search normalization, index reuse and large catalogue retention.

### Browser-rendered tests

A test-only Vite harness renders the actual React card and explorer components in Chromium. It verifies:
- Semantic card markup and metadata.
- Actions are present only when supplied and available.
- Unavailable cards suppress actions.
- Details panel Escape behavior and focus restoration.
- Search labeling, empty state and narrow viewport overflow.

The harness is test-only and is not imported by production application entry points.

## Commands

From frontend:
- npm run build
- npx playwright test tests/e2e/capability-registry.spec.ts
- npx playwright test tests/e2e/capability-render.spec.ts

## Known integration boundary

Tests exercise the Chat 05 component system independently of the final landing shell. They do not claim cross-workstream visual acceptance, live Chat 03 transport, guest authorization enforcement or real module previews.
