# Landing v1.0.0 Contract Fixture Manifest — WS-07

**Source branch:** `docs/landing-phase2-contracts`  
**Source commit:** `3632a55ceac6a88bedc436af09754bc01b23c719` (PR #39 head)  
**Validator:** `scripts/validate_landing_contracts.py` at blob `67339fc6e724b53888ee1c26b620b006397c8a5f`  
**Purpose:** Pin the normative schema inputs for Chat 07 conformance work. This is a manifest, not a copy or modification of producer schemas.

| Schema | Blob SHA | Required top-level fields |
|---|---|---|
| `approval.schema.json` | `97f05b1bb9c6295d9140c24839cfb53678d711ed` | approval_id, task_id, step_id, plan_revision, capability_id, capability_version, argument_digest, target_digest, status, created_at, expires_at |
| `audit-event.schema.json` | `0b37c361b004bd8adc377661268e73a6724d295b` | event_id, occurred_at, request_id, actor, action, target, decision, result, redaction_version |
| `capability.schema.json` | `22d9b62209d9d1c1fd59f7e964505dac16650635` | id, version, name, description, category, input_schema, output_schema, risk_tier, required_permissions, guest_allowed, requires_confirmation, idempotency, timeout_ms, verification, availability |
| `conversation.schema.json` | `3b15261c548f0e5b7c4a8def030025ec00d9d6fd` | conversation_id, status, created_at, updated_at, messages |
| `error-envelope.schema.json` | `04e3c2d7f1af0e473d341e788167afc16eb02f5b` | error, meta |
| `event.schema.json` | `a7c288cfdd56dbff6bf33f4330d4b7ebe1fa204e` | event_id, event_version, task_id, conversation_id, sequence, occurred_at, type, payload |
| `identity.schema.json` | `a8d12fe48cc57b0b5864e52e1e8f451ed332c2c0` | kind, access_tier |
| `model-request.schema.json` | `b84a8bbde48a93de59fc082f9b19c348ce5989cc` | request_id, task_id, purpose, model_policy, messages, response_schema, limits |
| `policy-decision.schema.json` | `36d0f28dc705b087ae54ef524250d982ddef5aca` | decision_id, outcome, reason_code, policy_version, actor, task_id, step_id, plan_revision, capability, argument_digest, target_digest, effect_summary, evaluated_at, expires_at |
| `retrieval-result.schema.json` | `b90ca7cbd789fabcf363cd7c98874711d871ede8` | query_id, retrieval_version, results, truncated |
| `task-create-request.schema.json` | `5ee44856b01b81151268d287ba43688e6d1bcc6f` | message, execution_preference |
| `task.schema.json` | `a57b54fc5f55372143fd83bae7f08b1003a06a6e` | task_id, conversation_id, status, status_version, plan, created_at, updated_at |

All 12 files were fetched from the exact Phase 2 contracts ref and individually parsed as JSON during Phase 1 inspection. Each declares JSON Schema Draft 2020-12 and a top-level object schema. The existing validator performs the repository's full inventory, structural, local-reference, required/property consistency, task-status/event-type cross-check and required-document checks. WS-07 will invoke/reuse it; it will not create a second schema validator.

## Conformance test matrix

| Contract area | Positive cases | Negative / boundary cases | Authority to prove |
|---|---|---|---|
| API envelopes | success/error envelope, request ID, RFC3339 timestamps | malformed envelope, secret/stack leakage | backend response |
| Identity | guest and principal actor shape | body-supplied actor/owner/role/access tier | backend credential/session resolver |
| Conversations/tasks | owner-visible snapshots and legal transitions | cross-actor ID, invalid transition, duplicate idempotency key with changed body | backend storage/policy |
| Events | ordered sequence, duplicate suppression, replay | gap, duplicate ID, unknown type/version, stale terminal snapshot | backend event store + frontend reducer |
| Capabilities | valid server metadata and safe projection | unknown ID/version, unavailable, malformed schema, client-forged permission | server registry/policy |
| Approvals | exact-plan approval and single successful consumption | expiry, changed digest/revision, replay, sibling-step substitution, concurrent consumption | transactional backend policy/execution boundary |
| Model/retrieval | purpose schema, bounded authorized context, provenance | malformed/oversized output, untrusted instructions, unauthorized chunk, fabricated citation | backend adapter/context builder |
| Audit | redacted server-generated record | tokens, raw prompt/context, secret args in audit | backend audit writer |
| Voice | adapter events, locale/fallback, permission lifecycle | denied/revoked permission, unsupported browser, cross-session transcript | WS-04 adapter + browser |
| Companion/UI | server state projection, fallback, text parity | fabricated completion/permission, resource leak, reduced-motion violation | WS-01 renderer + WS-02 UI |

## Exact fixture and implementation rules

1. Contract schemas remain sourced from PR #39; do not copy stale schemas into WS-07-owned folders.
2. Any schema change requires updating the pinned source SHA and version decision; tests must not silently accept a producer-local fork.
3. API/task/identity/policy tests must exercise backend enforcement. A mocked frontend response is not evidence of authorization.
4. Event reducer tests may use deterministic serialized event fixtures, but cross-workstream E2E must use the real server event endpoint.
5. Voice tests must call the WS-04-owned adapter; do not introduce another recognition adapter.
6. Capability tests must consume WS-05's trusted metadata when available; no hard-coded fake production cards.
7. No production runtime implementation is owned by this manifest.
