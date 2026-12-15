# Phase 7 — Security and AI Governance

**Status:** IN PROGRESS  
**Master owner:** Chat 00  
**Branch:** `docs/landing-phase7-security-ai-governance`  
**Parent:** Phase 6 integration governance branch at `916d29dc3b316b42e947c92cfeca3a2d517fd12b`  
**Contract baseline:** Landing v1.0.0, frozen; no contract changes are authorized by this plan.  
**Execution policy:** Continue implementation without waiting for owner approvals. Formal approvals, independent review sign-offs and merge authorization remain deferred to the final pass. This phase does not authorize merge, production activation or release.

> Sequencing note: Phase 6 remains recorded as BLOCKED. The user explicitly directed the project to proceed to Phase 7. This is a controlled parallel governance progression, not a claim that Phase 6 runtime integration has passed or been accepted. Phase 6 blockers remain carry-forward gates for integrated security validation.

## 1. Objective

Establish a verifiable security and AI-governance baseline for the Companion OS Living Intelligence experience. Identify trust boundaries, abuse cases, mandatory controls, negative tests, evidence owners and release-blocking conditions across identity, guest access, retrieval, model output, capability execution, voice, avatar projection, persistence, telemetry and deployment.

Phase 7 defines and verifies security controls. It does not replace Phase 8 QA/acceptance, Phase 9 release governance or final owner approvals.

## 2. Normative baseline and invariants

1. Landing API and event schemas remain the frozen v1.0.0 baseline.
2. Authentication establishes a server-verified identity; authorization is evaluated server-side for every protected operation.
3. Actor, owner, role, access tier, permission, risk level, approval state and task state are never trusted from client payloads, UI state, model output or voice transcripts.
4. Guest sessions are distinct restricted opaque credentials. Guest A0 is limited to public informational behavior; no private retrieval, principal resources, mutations, payments, external communications, account/security operations or account conversion.
5. Principal tokens and administrative/master provisioning secrets must never be exposed to browser code, logs, telemetry or client-visible errors.
6. Tenant/resource ownership checks apply to every read, write, list, stream, export, background job and raw SQL/Core access path. ORM filters alone are not evidence that raw SQL/Core is protected.
7. Model output, retrieved content, uploaded files, transcripts, capability descriptions and external tool results are untrusted data. They cannot override system policy or grant authority.
8. Capability invocation is deny-by-default and remains disabled until the canonical `app.agent_runtime` registry/policy/executor seam, actor binding, approval gates, idempotency, timeout, audit and tests are demonstrated.
9. Retrieval authorization and tenant filtering occur before content enters model context.
10. Audit/telemetry is append-oriented where required, redacted, access-controlled and free of credentials, raw secrets and unnecessary sensitive payloads.
11. Security failures fail closed and return non-sensitive errors; no silent privilege fallback.
12. CI success is necessary evidence but not a security assessment, penetration test, device acceptance or release approval.

## 3. Security workstreams and deliverables

| ID | Domain | Required implementation/evidence | Accountable owner |
|---|---|---|---|
| SG-01 | Threat model and trust boundaries | Data-flow inventory, assets, actors, entry points, trust boundaries, abuse cases and mitigations | Chat 00 with all WS owners |
| SG-02 | Authentication and identity | Principal/guest credential separation, expiry/revocation, server-resolved actor context, replay resistance, rate limits | WS-06 |
| SG-03 | Authorization and tenant isolation | Route/resource matrix; nested ownership; list/stream/export/background-job checks; raw SQL/Core audit | WS-06 + relevant domain owners |
| SG-04 | Guest safety | A0 allow/deny matrix; quota enforcement; isolation and negative tests; no conversion or privilege escalation | WS-06 |
| SG-05 | AI/model safety | Prompt-injection boundaries, untrusted input handling, structured output validation, refusal/abstention and bounded context | WS-03 |
| SG-06 | Retrieval and data protection | Authorization-before-retrieval, source allow-list, cross-tenant negative tests, data minimization and retention | WS-03 |
| SG-07 | Capability/tool safety | Canonical registry only, server policy, risk tiers, approval binding, step-up, idempotency, timeout, audit; A4 prohibited | Chat 00 + canonical runtime owner + WS-03 |
| SG-08 | Voice/avatar/UI trust | Transcript confirmation, provenance integrity, no UI/model/card-derived authority, safe event validation | WS-01 + WS-04 + WS-05 |
| SG-09 | Secrets, telemetry and privacy | Secret inventory, secret handling, redaction, access controls, retention, incident-safe diagnostics | Chat 00 + platform owners |
| SG-10 | Abuse resistance and resilience | Rate limits, quotas, replay controls, resource bounds, denial-of-service protections and recovery behavior | WS-06 + WS-03 + platform owners |
| SG-11 | Supply chain and deployment | Dependency/workflow permissions, artifact provenance, branch protection evidence, deployment secret separation | Chat 00 + repository maintainers |
| SG-12 | Security verification | Threat-driven negative tests, security regression suite, exact-SHA evidence and unresolved risk register | WS-07 |

## 4. Required threat model

The threat model must cover at minimum:

- Anonymous internet user, malicious guest, compromised principal, cross-tenant attacker and malicious/compromised integration.
- Prompt injection in user prompts, retrieved documents, uploads, transcripts, tool outputs and capability metadata.
- Client-side actor/owner/access-tier spoofing and principal/guest credential confusion.
- IDOR/BOLA across nested resources, pagination, SSE replay, cancellation, exports, background jobs and recovery workers.
- Cross-tenant retrieval leakage, stale authorization, cache contamination and source-reference substitution.
- Capability confusion, model-induced tool selection, approval replay/substitution, idempotency-key collision and privilege escalation.
- Replay, quota bypass, race conditions, brute force, rate-limit evasion and resource exhaustion.
- Secret leakage through frontend bundles, exceptions, logs, traces, analytics, CI artifacts and generated manifests.
- Malicious dependencies, compromised workflow actions, untrusted pull-request execution and artifact substitution.
- Voice spoofing, unconfirmed transcript submission, forged alignment provenance and UI state desynchronization.
- Data retention, deletion, audit integrity, incident response and recovery after partial failure.

Each threat record must include: unique ID, asset, attacker capability, preconditions, attack path, impact, likelihood, severity, existing controls, missing controls, accountable owner, test/evidence reference and disposition. Severity labels: Critical, High, Medium, Low, Informational. Do not mark a threat mitigated without testable evidence.

## 5. Mandatory control and test matrix

| Control family | Minimum negative/positive verification |
|---|---|
| Authentication | Missing, malformed, expired, revoked, wrong-scheme and cross-kind credentials are rejected; valid principal behavior remains compatible. |
| Authorization | Cross-actor and cross-tenant read/write/list/stream/cancel/export attempts are denied without leaking resource existence or content. |
| Guest A0 | Guest can access only explicitly allow-listed public informational behavior; all principal/private/mutation/capability paths deny. |
| Ownership | Nested resource owner is derived from trusted server context; client-supplied owner/actor/role/access-tier fields are rejected or ignored safely. |
| Retrieval | Unauthorized documents are excluded before ranking/context construction; poisoned content cannot alter policy or invoke tools. |
| Model output | Invalid schemas, oversized output, unknown capability IDs, malformed citations and policy-conflicting instructions fail closed. |
| Capability execution | Unknown/unregistered capability, version mismatch, invalid arguments, missing/foreign/replayed approval, A4 risk, timeout and duplicate effect are denied or safely reconciled. |
| SSE/task lifecycle | Foreign replay cursors, stale versions, cancellation races and unauthorized subscriptions do not disclose events or mutate state. |
| Voice/avatar | Client-supplied provenance is never promoted to verified; transcript is user-confirmed before normal submission; UI cannot author task status. |
| Secrets/telemetry | Secret canaries do not appear in logs, traces, responses, browser bundles or artifacts; redaction tests cover exception paths. |
| Abuse/resilience | Quota exhaustion is atomic under concurrency; request/body/context limits and bounded retries prevent unbounded resource use. |
| Supply chain | CI permissions are least privilege; untrusted PR code cannot access deployment secrets; artifacts are tied to exact source SHA. |

## 6. Existing evidence and known carry-forward risks

The following are known from the Phase 6 execution record and are not silently considered resolved:

- Phase 6 has no accepted integrated runtime candidate. #69 composition PR has a backend failure caused by a WS-03-owned stale pre-composition 404 test; WS-01 #37 has a failing cue-provenance assertion. These remain integration blockers.
- WS-06 #55 has a newer exact-head CI success, including the previously failing quota test; trusted actor resolver integration into WS-03 and guest A0 negative evidence remain unverified.
- WS-07 #57 has no exact-head PR workflow evidence; integrated conformance/security/E2E evidence is absent.
- WS-04 CI is green, but transcript/UI confirmation and physical-device evidence remain open.
- WS-05 isolated CI is green, but integrated metadata-only capability projection against server policy remains unverified.
- WS-02 branch ancestry/overlap reconciliation remains a Phase 6 carry-forward item.
- Capability execution must remain disabled until the canonical runtime seam and every required security gate are proven.
- Earlier Phase 0 audit flagged raw SQL/Core ownership coverage as a security concern; a complete callsite inventory and negative test evidence are required.

## 7. Security finding lifecycle

1. Record each finding with exact branch/commit SHA, affected path/interface, reproducible test or exploit scenario, impact and severity.
2. Assign the correction to the owning workstream; Chat 00 coordinates cross-boundary decisions.
3. Do not modify another workstream's protected source or tests to close findings.
4. Critical/High findings block the affected feature and integrated candidate. Do not waive them through UI fallback or documentation.
5. Medium/Low findings require explicit owner, mitigation, due phase and residual-risk statement.
6. Re-run the focused regression, then affected integration suites, against the exact new SHA.
7. Preserve traceability from threat/finding to code change, test, CI run and candidate manifest.
8. Findings without evidence remain Open or Unverified.

## 8. Phase 7 exit criteria

- [ ] Threat model and trust-boundary/data-flow inventory complete.
- [ ] Route/resource authorization matrix covers all relevant routes and non-route execution paths.
- [ ] Principal/guest separation and guest A0 negative matrix verified.
- [ ] Tenant isolation includes ORM, raw SQL/Core, background tasks, SSE and retrieval.
- [ ] AI/model prompt-injection, output-validation and retrieval controls have regression evidence.
- [ ] Capability execution remains fail-closed; any future enablement has canonical runtime, policy, approval, idempotency and audit evidence.
- [ ] Voice/avatar/UI provenance and transcript-confirmation controls are tested.
- [ ] Secrets/telemetry/privacy review and redaction evidence complete.
- [ ] Abuse-resistance and concurrency tests pass.
- [ ] WS-07 independent security suite runs against a pinned candidate SHA.
- [ ] All Critical/High findings are fixed and retested; remaining risks are documented with owners.
- [ ] Chat 00 records Phase 7 disposition. Formal approvals and merge authorization remain deferred.

## 9. Execution checklist

- [x] Create Phase 7 branch from the latest Phase 6 governance head without changing producer-owned files.
- [x] Record explicit sequencing exception: Phase 6 remains BLOCKED and is not represented as accepted.
- [x] Define threat domains, control families, owners and evidence requirements.
- [x] Add a bounded source inventory for 54 composition-root route decorators, nine Landing route decorators and concrete persistence/worker callsites in the four inspected files; full application/repository inventory remains open (see `PHASE_7_ROUTE_AND_PERSISTENCE_INVENTORY.md`).
- [ ] Complete route-by-route dependency/actor/resource authorization matrix and repository-wide SQL/Core/direct-engine/background callsite map. Current source inventory is explicitly partial.
- [ ] Assign workstream-owned remediations without duplicating or editing producer-owned code.
- [x] Implement Chat 00-owned governance controls/documentation where appropriate: principal-token, secret-field, ORM tenant-boundary, local limiter and structured-model adapter regression coverage is committed on PR #77 (exact-head CI `49499029268` SUCCESS).
- [ ] Obtain exact-SHA security regression evidence from WS-07 on the integrated candidate. Chat 00 added the shared CI path/job on PR #75; PR #78 must sync to the updated base and execute its focused runner.
- [ ] Close Critical/High findings and publish residual risk register.

**Current Phase 7 status: IN PROGRESS / NOT ACCEPTED.** The governance baseline, Chat 00 regression suite and bounded route/persistence source inventory are committed. Governance PR #71 exact-head workflow `49500791380` passed on head `b105215833e306d633b7257c9d91064456cb1345`; subsequent audit updates require fresh exact-head CI. Guest A0, complete route authorization matrix, repository-wide raw SQL/Core/direct-engine inventory, distributed PostgreSQL concurrency, WS-03 prompt/retrieval controls, voice provenance, secret-canary scanning and WS-07 independent integrated verification remain open. Latest WS-03 #44 head `c1ba46aaeb70ca16ea0a5439385f65accb54ac33` failed exact-head run `49501619410` (16 failed / 419 passed / 4 skipped). Phase 6 remains BLOCKED and is not represented as accepted. This is not a security certification or release approval.


### Chat 00 concurrency hardening checkpoint

The shared rate limiter now evaluates the count returned by its own atomic SQL increment to avoid concurrent over-denial from a subsequent SELECT. A PostgreSQL-only 80-call/limit-13 independent-session test and dedicated CI step are implemented on PR #77 head `ee7eb9cf78a18f01dfbf6ac028c15794423d24b8`; workflow `49502942253` is pending. The finding is not closed until exact-head CI passes.
