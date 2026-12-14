# COS-01 to COS-18 — Product Ecosystem Mapping

**Status:** architecture mapping baseline; not a completion declaration.  
**Scope authority:** `docs/PRODUCT_SPEC.md` and `docs/ARCHITECTURE.md`.  
**Rule:** map existing implementations first. Do not create a second implementation for an already-owned capability.

## Ecosystem map

| ID | Proposed ecosystem | Existing implementation owner(s) | Current evidence | Gap / boundary | Priority |
|---|---|---|---|---|---|
| COS-01 | Identity & Security | `auth_routes.py`, `security.py`, `security_ops.py`, `db.py`, `models.py` | Principal provisioning, signed/versioned bearer tokens, logout revocation, principal ORM scope, production configuration checks, audit/readiness | Complete endpoint/raw-SQL authorization audit, negative cross-principal tests, credential rotation/recovery policy and external security review remain | P0 |
| COS-02 | AI Companion | `main.py`, `services.py`, `llm.py`, frontend Companion components, `character_studio/` | Conversation persistence, deterministic/model-backed chat, retrieved memory context, character renderer/timeline foundation | End-to-end context controls, streaming/voice and authored character/lip-sync acceptance are not established | P0 |
| COS-03 | Academy | `academy.py`, `academy_*.py`, `knowledge_library.py`, Academy frontend | Backend-owned course/lesson resources, paths, knowledge retrieval, assessment/evidence and performance intelligence | Full learner journey, lesson provenance/quality, prerequisites, recovery and evidence correctness require acceptance | P0 |
| COS-04 | Intelligence Engine | `llm.py`, `services.py`, `intelligence.py`, `intelligence_hub.py`, `agent_runtime.py` | Configured provider adapter, deterministic fallback, domain intelligence and bounded approval-aware tool runtime | Provider routing/evaluation, grounding, prompt-injection resistance, telemetry, budgets and fallback quality need gates | P0 |
| COS-05 | Memory System | `models.py`, `services.py`, memory API in `main.py` | Persistent principal-owned memory and lexical retrieval; optional local embedding retrieval | Full lifecycle, provenance, deletion/retention, retrieval evaluation and injection-resistant context assembly need verification | P0 |
| COS-06 | Academic Game Arena | `engineering_routes.py`, `challenges.py`, `sandbox.py`, Academy evidence | Challenge catalogue, assessment, attempt history, Docker-gated execution | Scoring integrity, anti-cheat boundary, accessibility, progression and evidence linkage need acceptance | P1 |
| COS-07 | Content Creation Studio | `productivity.py`, `integrations.py`, frontend creator workspace | Draft/review/publishing foundation and credential-gated provider adapters | Asset/editor completeness, revisions, previews, retries and duplicate-publish prevention need acceptance | P1 |
| COS-08 | Video & Reels Studio | `productivity.py`, media integration adapters, `character_studio/` | YouTube publishing path and media/render foundation | Full editing timeline, reusable templates, export, audio/subtitle sync and target runtime validation are not established | P2 |
| COS-09 | 3D & Creative Studio | `character_studio/`, frontend Three.js components | Character profiles, timeline/render job foundation and procedural Three.js fallback | Final authored assets, Blender pipeline and production render validation remain external/unfinished gates | P2 |
| COS-10 | Productivity & Scheduling | `productivity.py`, `proactive.py`, `daily_os_intelligence.py`, `models.py` | Goals/activity evidence, persistent notifications, in-process proactive scheduler | Durable distributed scheduling, restart/retry, timezone and multi-instance semantics require verification | P1 |
| COS-11 | Learn & Earn | `academy_workflows.py`, `business_intelligence.py`, `models.py` | Career evidence/resume surface, business ledger and earning-related workflows | End-to-end skill-to-portfolio-to-opportunity journey and verified outcome boundaries need acceptance | P2 |
| COS-12 | Developer Studio | `engineering_routes.py`, `sandbox.py`, `academy_workflows.py`, project/workspace resources | Engineering challenges, isolated code execution and project/workspace workflows | Full IDE lifecycle, artifact provenance, project delivery and resource isolation require acceptance | P2 |
| COS-13 | Knowledge & Research | `knowledge_library.py`, `intelligence_hub.py`, companion/Academy retrieval | Document ingestion, chunking, retrieval and knowledge-backed workflows | Citation/provenance quality, source refresh, ingestion lifecycle and adversarial document testing need acceptance | P1 |
| COS-14 | Social & Community | No general community owner established | Product spec explicitly excludes real-time multi-user collaboration for current single-user release | Do not implement public social/community features without approved scope, identity model, moderation and threat model | P2 |
| COS-15 | Finance & Business | `business_intelligence.py`, `models.py`, Razorpay adapters | Owner-scoped integer-minor-unit ledger and payment integration foundation | Reconciliation, refunds/webhooks, reporting controls and accounting acceptance need verification | P3 |
| COS-16 | Marketplace | No marketplace domain owner established | No complete marketplace is established in current product specification | Defer until product scope, seller/buyer model, entitlements, payments, disputes and moderation are approved | P3 |
| COS-17 | Notifications & Integrations | `proactive.py`, `integrations.py`, `models.py` | In-app notifications, OAuth adapters and payment integration | External email/push/SMS are not claimed; provider approval, retry and delivery status need external tests | P1 |
| COS-18 | Platform Administration | `main.py`, `security_ops.py`, `config.py`, CI workflows and ops scripts | Startup migrations, readiness, security audit API, production configuration checks and CI | Operational monitoring, backup restore evidence, admin governance, deployment/rollback and independent security validation remain | P0 |

## P0 foundation gate

P0 comprises COS-01 through COS-05 and COS-18. A P0 ecosystem is complete only when all of the following are evidenced:

1. Its mapped existing implementation is the single source of truth; duplicate/legacy paths are documented or removed safely.
2. Private API reads and writes enforce principal authorization, including nested/child records, bulk DML and raw SQL.
3. Authentication/token lifecycle and production configuration have positive and negative tests.
4. AI/Companion/Memory behavior has deterministic fallback, bounded provider use, safe context assembly and privacy lifecycle tests.
5. Academy has a complete persisted learner journey with valid assessment/evidence and recoverable failures.
6. Platform readiness, migrations, backups/restore, CI and rollback have repeatable evidence.
7. All required repository CI checks pass on the exact candidate commit. External credentials, live providers, deployment, runtime hardware and independent penetration testing are listed separately and are not inferred from unit tests.

## Priority state

| Priority | Ecosystems | State |
|---|---|---|
| P0 | COS-01, COS-02, COS-03, COS-04, COS-05, COS-18 | IN PROGRESS — mapped; acceptance gates remain open |
| P1 | COS-06, COS-07, COS-10, COS-13, COS-17 | IMPLEMENTED-LOCAL BASELINE — acceptance and external provider verification remain open |
| P2 | COS-08, COS-09, COS-11, COS-12, COS-14 | PARTIAL / RUNTIME-GATED — local workflow foundations exist; media runtime verification is external; COS-14 is deferred by current single-user product scope |
| P3 | COS-15, COS-16 | PARTIAL — COS-15 local ledger/invoice foundations exist with Razorpay test-mode verification open; COS-16 marketplace is deferred pending an approved product and trust model |

## Implementation order

1. Finish P0 authorization and data isolation audit before new feature work.
2. Complete P0 Companion, Intelligence, Memory and Academy end-to-end journeys.
3. Close P0 administration/operations release gates.
4. Advance to P1, then P2, then P3. Do not mark a priority complete based on a document, endpoint count or isolated unit tests alone.


## P1–P3 scope and completion boundary (December 2026)

### P1 — local implementation and remaining acceptance

- COS-06 Academic Game Arena has the track catalogue, hidden-test challenge submission, Docker-gated execution, interviews, daily challenge, mentor and evidence integration. Completion still requires the complete learner loop and target-machine sandbox/browser acceptance.
- COS-07 Creator Studio has editable/versioned drafts, review/ready gates and credential-gated LinkedIn, YouTube and Instagram publishing. External publishing now reserves a draft atomically before the provider call; ambiguous provider failures lock the draft in `outcome_unknown` until an explicit reconciliation action, preventing blind duplicate posts. Provider account approval and live publish/reconcile checks remain external.
- COS-10 Productivity has owner-scoped workspaces/tasks and persistent in-app notifications. Notification idempotency keys are now owner-namespaced; cross-principal regression coverage verifies that two principals may use the same client key without colliding or reading each other's notifications. Distributed scheduler/restart semantics remain unclaimed.
- COS-13 Knowledge & Research has document ingestion, bounded OCR, chunk provenance, hybrid retrieval, source-grounded responses, quiz history and document-derived learning paths. Source quality, adversarial ingestion and retrieval evaluation still require acceptance.
- COS-17 Notifications & Integrations has in-app notification workflows, OAuth adapters and Razorpay webhook foundations. Live provider credentials, OAuth app approvals and multi-instance delivery tests remain external gates. Push/email/SMS are not claimed.

### P2 — local foundation versus external media runtime and product scope

- COS-08 Video & Reels Studio has media/render workflow foundations, but it is not a complete nonlinear editor or a target-machine-validated export pipeline. Blender/FFmpeg/TTS/MFA execution, subtitle/audio sync, render recovery and visual QA are explicit external gates.
- COS-09 3D & Creative Studio has character profiles, timelines, render jobs and a Three.js procedural fallback. Final authored assets, rig/morph-target validation, Blender export and phoneme-aligned lip sync are not represented as complete.
- COS-11 Learn & Earn has career/portfolio and business workflow foundations. No guaranteed earning outcomes are implied; a verified skill-to-portfolio-to-opportunity journey still needs acceptance.
- COS-12 Developer Studio has workspace/project, artifact, engineering sandbox and GitHub publishing foundations. Full multi-file project lifecycle, provenance, partial publish recovery and browser preview isolation remain acceptance gates.
- COS-14 Social & Community is intentionally deferred. The product spec defines a personal single-user growth environment and excludes real-time multi-user collaboration. Do not build public feeds, messaging, follows, groups or community moderation until a separate product decision approves identity, privacy, moderation, abuse handling and operational scope.

### P3 — finance boundary and marketplace deferral

- COS-15 Finance & Business has an owner-scoped integer-minor-unit ledger, invoice state machine, usage quotas, subscription records and signed Razorpay webhook/refund foundations. It is an internal management ledger, not statutory accounting/tax software. Razorpay test-mode reconciliation remains an external gate.
- COS-16 Marketplace is intentionally deferred. There is no approved buyer/seller model, listing lifecycle, entitlement model, fee/refund/dispute policy, fraud controls, moderation or marketplace-specific data model. Building checkout/listing placeholders would not constitute a safe marketplace.

**Completion rule:** These descriptions distinguish shipped local code from acceptance and external dependencies. P1, P2 and P3 must not be reported as fully complete until the relevant end-to-end tests and external runtime/provider gates are evidenced. Scope-deferred ecosystems are not implementation failures; they require explicit product approval before work begins.
