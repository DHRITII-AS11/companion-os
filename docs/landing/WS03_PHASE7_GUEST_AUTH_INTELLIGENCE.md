# WS-03 Phase 7 — Guest Trial and Authentication-Aware Intelligence

**Status:** WS-03 policy primitives and regression tests implemented. Guest trial remains disabled pending Chat 06's trusted guest-session resolver and cross-workstream integration.

## Actor model

The new `app.landing.intelligence.access` module models five server-resolved actor classes: anonymous visitor, guest trial user, authenticated user, workspace member and administrator.

Authenticated principals may be derived only from the existing principal-auth dependency's verified `user_id` result. Guest, workspace and administrator contexts require an explicit `server_resolved=True` marker from their owning trusted resolver; workspace membership requires a workspace ID and administrator status requires an explicit verified platform-admin assertion. Client headers/body claims are not accepted as actor authority.

## Guest restrictions

`GUEST_TRIAL_ENABLED` is deliberately false until Chat 06 supplies the signed guest identity/session contract. Anonymous and guest contexts have no model access, zero model request/token budget, no memory retention, tools, agents, uploads or external integrations. The policy service rejects guest feature access server-side. No guest session issuance or authentication behavior was added to the Chat 03 router.

## Guest-to-user transition

`plan_guest_to_user_transition` creates a transfer manifest only after explicit consent. It accepts server-vetted eligible conversation IDs, removes duplicate, temporary and sensitive IDs, caps the transfer list, and always assigns the destination permission context to `authenticated_user`. It does not move data, copy credentials, transfer permissions or elevate guest state. Chat 06 owns the transactional identity link/resource transfer.

## Usage and cost accounting

`app.landing.intelligence.usage` adds typed provider-originated usage observations for input/output/cached tokens, provider/model, latency, tool cost and agent cost. It rejects client-originated values, negative/bool counts, cached tokens above input tokens, and actor/session mismatches. A store protocol supports per-session aggregation; preflight checks enforce server-estimated per-request limits and request quotas before provider invocation.

The existing shared `complete_json` adapter does not currently expose provider token usage or provider billing metadata. Therefore this phase does not claim live provider token/cost accounting. The provider adapter and canonical tool/agent runtime owners must supply trusted observations and a durable UsageStore before production accounting is enabled.

## Security regression coverage

- Every route declared by the Landing router must include the existing principal auth dependency, including SSE/replay/cancel.
- Missing, malformed, expired and legacy-local credentials are denied.
- Cross-principal conversation read/task admission and task read/cancel/SSE access return non-disclosing 404s.
- Guest policy is fail-closed for model, tools, agents, uploads and external integrations.
- Guest transition requires consent and excludes temporary/sensitive state.
- Usage rejects client-reported values and mismatched principal IDs.
- Existing retrieval prompt-injection and capability-seam tests remain part of the WS-03 regression suite.

## Cross-workstream dependencies / non-claims

- Chat 06: guest session resolver, guest-to-principal linking, transactional transfer, and guest A0 deny integration tests.
- Chat 00: central composition/runtime bindings; this phase does not edit `backend/app/main.py`.
- Canonical runtime owner: durable usage store and trusted tool/agent cost observations.
- Chat 07: independent security/integration verification.
- No guest trial, workspace membership, administrator session issuance, durable usage ledger, or live token billing is claimed as operational.
