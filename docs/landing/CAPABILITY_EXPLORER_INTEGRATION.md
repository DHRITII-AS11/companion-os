# Chat 02 × Chat 05 — Capability Explorer shell integration

**Status:** implementation candidate; exact-head CI and integrated acceptance pending.  
**Shell owner:** Chat 02. **Presentation owner:** Chat 05. **API/policy owner:** Chat 03.  
**Candidate base:** Chat 02 public-shell PR #98 head `54dfc2683d20c08050ba720c838de4574fb380e0`.

## Route and trust boundary

- The actual Chat 05 `CapabilityExplorer` is mounted at the authenticated workspace route `/app#/capabilities`.
- The route is part of the existing `App` tree, which is rendered behind the existing `AuthGate`.
- The public `LandingExperience` remains a public A0 marketing/discovery page. It does not mount the explorer and does not call `GET /api/v1/landing/capabilities`. Its capability-area cards remain descriptive and link users into the authenticated workspace.
- The explorer transport uses the shared `frontend/src/api.ts` client. The bearer token is attached by that transport; the backend derives the principal from the authenticated session.
- The adapter supplies the fixed `principal` audience only because the component is mounted under `AuthGate`. No audience, actor ID, permission or eligibility is read from URL/query parameters, browser storage, card metadata or model output.
- The response must be the versioned Landing envelope (`data.items`, `meta.api_version`, `meta.request_id`, `meta.served_at`). The complete list is strictly normalized; one malformed item rejects the entire payload.
- Discovery is presentation-only. Card selection opens metadata details; it does not execute a capability or grant authorization.

## Guest boundary

No guest explorer or guest catalogue is mounted. Guest Landing remains identity-only. The public page offers a sign-in route for capability exploration and never calls the principal-only endpoint. A guest session therefore cannot gain access by changing frontend metadata or constructing a route URL; backend authorization remains authoritative.

## UX states

The authenticated route handles:
- loading while the catalogue request is pending;
- valid empty catalogue;
- populated catalogue using the Chat 05 card/search/category/details UI;
- API/network failure with retry;
- malformed envelope or descriptor rejection;
- 401/403 session denial with a return-to-sign-in path.

## Automated browser coverage

`frontend/tests/capability-explorer-integration.spec.ts` covers public no-fetch/guest boundary, authenticated shell mount and populated cards, loading, empty, malformed payload, retryable API error and principal-session denial.

## Integration dependencies and limits

- The consumer targets the Chat 03 Landing API v1.0.0 response contract. The canonical registry implementation and feature gate are delivered separately in PR #102; this PR does not duplicate backend registry, policy or executor code.
- Until the registry integration is composed into the same candidate and explicitly enabled by environment rollout, a valid empty catalogue is expected and rendered as an empty state.
- Guest capability access, execution actions, write capabilities, approval issuance, merge, deployment and production enablement are not included or authorized.
- Exact-head CI and cross-workstream Chat 07 verification are required before acceptance.
