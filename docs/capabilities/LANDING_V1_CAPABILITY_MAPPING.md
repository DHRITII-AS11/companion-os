# Chat 05 — Landing v1.0.0 Capability Projection Mapping

**Contract source:** Chat 00 shared Landing v1.0.0 baseline, PR #39, branch `docs/landing-phase2-contracts`, commit `3632a55ceac6a88bedc436af09754bc01b23c719`.
**Consumer owner:** Chat 05 / WS-05.
**Purpose:** Map the canonical capability metadata contract into a read-only card view model.

## Authority and integration boundary

- The canonical executable catalogue is the trusted server registry defined by Landing v1.0.0. Chat 05 does not create or maintain a second registry.
- `GET /api/v1/landing/capabilities` is the contract discovery endpoint. The API contract defines that the server returns only capabilities visible to the current actor.
- The frontend must use the existing central `frontend/src/api.ts` transport and a server-resolved actor/session context. The mapper accepts already extracted capability records and an explicit resolved audience; it does not issue HTTP requests, derive identity, or authorize.
- The shared contract explicitly records that this endpoint and full Landing runtime are not implemented by the contract-definition PR. No endpoint call is wired until the runtime producer publishes the implementation.
- Backend policy and ownership checks remain authoritative. Client-side normalization/filtering only prevents malformed or unsafe presentation.

## Canonical metadata mapping

| Landing v1.0.0 field | Chat 05 presentation mapping | Rule |
|---|---|---|
| `id` | `id` | Preserve stable registry identifier |
| `version` | `version` | Require numeric major.minor.patch |
| `name` | `title` | Display label |
| `description` | `summary` | Display summary |
| `category` | `category` | Accept only the six contract enum values |
| `risk_tier` | `riskTier` | Preserve A0–A4; never downgrade |
| `guest_allowed` | `accessRequirement`, `maturity.guestEligible` | Guest eligibility metadata only; not authorization |
| `requires_confirmation` | `confirmationRequired` | Display hint; owning runtime still enforces confirmation |
| `availability` | `availability` | `available` remains available; `disabled`/`unavailable` become unavailable |
| `required_permissions` | Not projected | Internal permission identifiers are not exposed in public cards |
| `input_schema`, `output_schema` | Not projected to card model | Input schemas may be exposed only through the contract's safe subset when a dedicated detail/preview surface is implemented |
| `idempotency`, `timeout_ms`, `verification`, `feature_flag`, `owner_workstream` | Not projected | Runtime/control metadata; no leakage into public card model |
| Registry status/progress | No status badge | Capability metadata does not establish live task/agent status |

The shared capability schema does not define a card destination, preview, tags, intent hints, implementation/test maturity, or persisted execution status. These fields therefore remain `null`, `false`, empty, or `unknown` in the presentation projection. Chat 05 does not infer routes, preview availability, maturity, recommendations, or activity from capability names.

## Audience handling

- Audience is supplied by the already resolved session context, never by a user-controlled query parameter.
- Guest projections are accepted only for `guest_allowed=true` and `risk_tier=A0`.
- Principal projections are still server-filtered. A client-side `authenticated` label is descriptive only and grants no access.
- A malformed record or guest-policy mismatch rejects the full list rather than rendering a partial/ambiguous catalogue.

## Contract conformance notes

- The v1.0.0 capability metadata schema uses `available | disabled | unavailable`; Chat 05 maps both non-available states to the existing card model's unavailable state.
- The published capability schema's version regex is over-escaped relative to the documented SemVer requirement. Chat 05 enforces the documented numeric major.minor.patch form locally and records the schema discrepancy for shared-contract governance; it does not edit Chat 00-owned schema files.
- The API contract specifies the endpoint and actor filtering but does not fully specify the list's inner JSON property names. The mapper intentionally accepts an extracted array of capability records, avoiding an invented response envelope. The exact envelope adapter must be added only when the runtime endpoint implementation pins it.
- Contract source documentation explicitly says runtime endpoints are not implemented in the contract-definition phase. This PR therefore completes the Chat 05 consumer-side projection, not backend registry publication or production discovery.

## Implementation

- `frontend/src/capabilities/types.ts`: presentation model includes contract version and risk tier.
- `frontend/src/capabilities/normalizeCapability.ts`: strict version, risk, visibility, access, availability and status validation.
- `frontend/src/capabilities/catalogueAdapter.ts`: Landing v1.0.0 mapping, guest A0 enforcement for presentation, all-or-nothing list normalization and safe recommendation ordering.
- `frontend/tests/e2e/capability-registry.spec.ts`: contract mapping, malformed metadata, guest restrictions, permission/feature-flag non-disclosure and catalogue completeness coverage.

No code in Chat 00, Chat 03, Chat 06 or other workstream-owned paths is modified.
