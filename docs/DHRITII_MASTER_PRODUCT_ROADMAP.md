# DHritii Companion OS — Master Product & Engineering Roadmap

**Document status:** Proposed canonical execution roadmap  
**Version:** 1.0  
**Repository baseline inspected:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Execution rule:** This roadmap supersedes fragmented completion claims as the whole-product execution and monitoring source of truth once reviewed and accepted. Existing code is a starting point, not proof that a capability is complete.

---

## 1. Product north star

DHritii is a personal AI operating environment for learning, engineering, creating, earning, and growing. Its defining outcome is not the number of screens, agents, courses, or completed tasks. It is the user's ability to independently understand unfamiliar systems, solve consequential real-world problems, make technically and commercially sound decisions, build working solutions, and prove the result.

The platform must connect:

**Learn → Understand systems → Investigate problems → Decide → Build → Measure → Prove → Communicate → Grow**

The product is designed around one primary user initially. Do not silently expand the architecture into a multi-tenant SaaS or real-time team collaboration product. Keep ownership boundaries explicit so that a future expansion is possible without falsely claiming it exists today.

### 1.1 Product outcome pillars

1. **Knowledge Intelligence** — CSE foundations, advanced computing, structured courses, research and concept mastery.
2. **Business Intelligence** — realistic enterprise problems, business context, stakeholder impact, economics, trade-offs and decision-making.
3. **Engineering Intelligence** — architecture, coding, debugging, testing, performance, reliability, security and OSS contribution.
4. **Execution Intelligence** — AI models, agents, companions, tools, projects, automation and connected workflows.
5. **Growth Intelligence** — goals, deliberate practice, evidence, skills, reflection, portfolio and career progression.
6. **Creative Intelligence** — 3D character creation, interactive media, content creation and authorized social publishing.

### 1.2 Non-negotiable product principles

- Real functionality over visual demos; real persistence over browser-only state where the workflow requires persistence.
- Evidence over self-reported completion; measurement over intuition; reproducibility over claims.
- Deep completion over breadth. Do not begin a new feature tranche while the current tranche's functional, UI, test and documentation gates are open.
- Human control for consequential actions: permissions, previews, explicit confirmation, audit trails and recovery.
- Model-agnostic AI architecture. Never claim every model equals ChatGPT's advanced models. Establish measurable task-specific quality and route to the best available model within latency, privacy, cost and hardware constraints.
- Elegant UI must remain usable, accessible, responsive and fast. Motion is purposeful, not decorative obstruction.
- Honest capability labels: absent, placeholder, scaffolded, partial, implemented, tested, integrated, runtime-verified, production-ready.
- The master roadmap is a living contract. Changes require a recorded rationale, dependency impact and acceptance criteria.

---

## 2. Product scope inventory

The audit must discover every route, navigation destination, page, modal, component, backend router, service, model, migration, scheduled job, integration, feature flag, environment variable, external runtime, test and user-visible claim. The inventory below is the minimum expected scope; repository discovery may add more.

### 2.1 Platform shell and account experience
- Application shell, navigation, command/search, global notifications, onboarding, empty/loading/error/offline states.
- Profile, account identity, session lifecycle, device management, security, privacy, consent, data export/erasure, preferences, theme, accessibility, language, notification and integration settings.
- Responsive layouts for desktop, tablet and mobile; keyboard and screen-reader support.

### 2.2 Personal AI and companions
- Persistent chat, conversation history, context selection, attachments, citations, streaming, interruption, retry, regeneration and feedback.
- User memory lifecycle: capture, provenance, retrieval, correction, expiry, deletion and consent.
- Companion catalogue, companion creation, identity/personality/role configuration, knowledge scope, tool permissions, memory policy, voice, avatar, versioning, testing, sharing/export where supported, archive/delete.
- 3D character studio: authored assets, GLB/GLTF import/export, rig, materials, expressions, gestures, animation, audio, visemes/lip-sync, accessibility fallback and performance controls.

### 2.3 AI model and agent platform
- Provider/model registry, model gateway, capability metadata, routing, fallback, budget/latency controls, prompt/version registry, structured outputs, tool calling, streaming, safety and evaluations.
- Specialist agents, agent builder/configuration, plans, approval, scoped tools, execution, checkpoints, cancellation, retries, audit, artifacts, recovery and observability.
- Local model/runtime support where practical; cloud models remain optional and credential-gated.

### 2.4 Academy and learning systems
- CSE foundations and advanced tracks; prerequisites, curriculum maps, courses, modules, lessons, references, examples, labs and projects.
- Quizzes, coding assessments, games, simulations, challenges, spaced retrieval, deliberate practice, revision, adaptive difficulty and mastery evidence.
- Interactive 3D visualizations for algorithms, data structures, OS, networks, databases, distributed systems, architecture and other suitable concepts.
- Learning analytics must distinguish exposure, practice, correctness, retention and demonstrated competence.

### 2.5 Enterprise problems and business-level reasoning
- Curated real-world case library with primary sources, dates, context, impact, constraints and uncertainty.
- Incident/postmortem investigation, stakeholder maps, business impact, root-cause analysis, hypotheses, measurements, solution alternatives, cost/risk analysis, decision memos, simulations and follow-up validation.
- Cases spanning developer, startup, growth-stage, enterprise and infrastructure scale.
- Technical/business trade-offs: reliability vs cost, latency vs throughput, consistency vs availability, build vs buy, cloud vs self-host, security vs usability, short-term mitigation vs durable remediation.

### 2.6 OSS and performance engineering
- OSS project explorer: repository structure, architecture, issue/PR archaeology, commit history, release notes, dependencies, governance, contribution rules and license awareness.
- Reproducible performance lab: workload definition, baseline, CPU/memory/allocations/GC/I/O/database/network profiling, latency distributions, throughput, concurrency, caching, algorithmic complexity, frontend rendering, build/startup performance, energy/cost where measurable.
- Tooling education: profilers, tracing, metrics, flame graphs, Linux perf, eBPF/bpftrace, OpenTelemetry, load testing and regression tracking.
- Before/after evidence, benchmark scripts, tests, decision records and upstream contribution artifacts.

### 2.7 Engineering and project delivery
- DSA and coding practice, hidden tests, hints, explanations, interview practice, code workspaces and safe execution.
- Project Forge: project creation, requirements, architecture, task plans, files, editor, build/test/run, issue tracking, review, evidence and publishing.
- Incident Lab, architecture canvas, API/database labs, ML/RAG labs, DevOps workflows and practical engineering simulations.
- Project evidence manager: artifact provenance, source commit, test output, benchmark, screenshots/logs, reviewer notes, timestamps, versions and portfolio links.

### 2.8 Journey, productivity and growth
- Overall Journey Companion: goals, current capability, gaps, recommended next action, milestones, focus, reminders, review and longitudinal reflection.
- Daily OS, task/workspace boards, schedules, feed, notes, activity capture, personal analytics and planning.
- Recommendations must be explainable, confidence-labelled and evidence-linked; no unsupported predictive claims.

### 2.9 Creation, social and business workflows
- Creator Studio: drafts, revisions, assets, review, approvals and publication history.
- Authorized social account connections and supported handlers for GitHub, YouTube, LinkedIn, Instagram/Meta and future providers; scopes, connection health, preview, explicit publish, retries and duplicate prevention.
- Business/earning workspace: opportunity research, service/product planning, proposals, invoices, ledger, subscriptions and payment integrations where actually supported. Clearly separate a personal management ledger from statutory accounting/tax compliance.
- Games, achievements, quests, community/social features only where the product specification defines a real single-user or authorized interaction model; do not add fake social feeds.

---

## 3. Roadmap execution model

This is a dependency-aware sequence, not a deadline promise. Each phase is completed deeply before its dependent phase is declared complete. Work can proceed in parallel only when dependencies and integration contracts are stable.

### Phase 0 — Repository truth, product discovery and gap audit
**Goal:** Establish what exists, what works, what is a placeholder and what the product must contain.

Tasks:
- Inventory every frontend route, nav item, component, modal, action and state.
- Inventory every backend router, endpoint, service, model, migration, scheduler, external adapter and environment setting.
- Map every feature to frontend ↔ API ↔ service ↔ persistence ↔ external dependency ↔ tests.
- Run baseline backend tests, frontend typecheck/build, browser tests, migration tests and exact-head CI.
- Inspect deployed frontend/API/database health where access permits; record unverified runtime dependencies.
- Classify every capability using the status vocabulary in Section 8.
- Record dead routes, inert controls, mock data, hard-coded responses, TODOs, unconnected APIs, duplicated implementations and contradictory docs.
- Produce route-to-feature matrix, API-to-UI matrix, dependency graph, risk register and baseline performance profile.

Exit gate:
- 100% of discovered user-visible navigation/actions mapped to an owner module and acceptance test.
- Every advertised feature classified with evidence and confidence.
- No unsupported claim of runtime/production verification.
- Baseline defects and release blockers recorded.

### Phase 1 — Product requirements, architecture and delivery governance
**Goal:** Turn the vision into precise, testable contracts.

Tasks:
- Define personas/use contexts, user journeys, non-goals, product boundaries and terminology.
- Write functional requirements and non-functional requirements for every module.
- Define domain boundaries, data ownership, API contracts, event contracts and integration contracts.
- Produce C4 context/container/component diagrams, data-flow diagrams and threat models.
- Define ADR process, feature flags, migrations, versioning, observability and deprecation policy.
- Create a dependency-aware work breakdown with task IDs, acceptance criteria, test evidence, risk, priority and prerequisites.
- Establish architecture review and definition-of-ready / definition-of-done gates.

Exit gate:
- No planned feature exists only as a title. Each has user value, behaviour, data, API, UI, security, tests and measurable acceptance criteria.
- Product spec, architecture, API and tracker agree.

### Phase 2 — Design system and premium interaction foundation
**Goal:** Deliver a cohesive Liquid Glass visual language, not isolated attractive screens.

Tasks:
- Define design tokens: color, semantic surfaces, glass opacity, blur, border, elevation, spacing, typography, radii, grid, breakpoints, motion and focus.
- Build reusable primitives: buttons, icon buttons, inputs, selects, command menus, tabs, segmented controls, cards, panels, dialogs, drawers, tooltips, toasts, tables, charts, code blocks, skeletons, empty states, errors and loading states.
- Define navigation, breadcrumbs, page headers, workspace layouts, command palette, global search and notification surfaces.
- Establish component anatomy, variants, states, interaction specs and usage examples in a living UI catalogue.
- Implement theme modes and contrast-safe glass surfaces; ensure text and controls remain legible over blur/translucency.
- Motion system: enter/exit, hover, press, focus, route transitions, list reorder, progress, chart transitions, 3D transitions and reduced-motion equivalents.
- Add visual regression snapshots and screenshot review at agreed viewport sizes.
- Enforce spacing/alignment via layout primitives, CSS variables and lintable conventions rather than arbitrary per-page offsets.

Exit gate:
- No bespoke unreviewed control where a shared primitive exists.
- All components have hover/focus/pressed/disabled/loading/error states as applicable.
- No clipping, overlap, inconsistent alignment or horizontal overflow at supported breakpoints.
- Keyboard, contrast, screen-reader and reduced-motion checks pass.
- Motion is smooth at target frame rates and does not block task completion.

### Phase 3 — Identity, settings, onboarding and user control
**Goal:** Make the product understandable and controllable for its user.

Tasks:
- Complete onboarding, profile, principal identity, session rotation/revocation, sign-in/out and recovery flows.
- Settings centre: account, appearance, accessibility, language, privacy, memory, notifications, connected apps, AI/model preferences, data export/delete and device sessions.
- Explain local vs remote storage and model/provider data handling.
- Build integration connection health, reconnect, disconnect and remote-revocation guidance.
- Add safe defaults, confirmation for destructive actions and recoverable failures.

Exit gate:
- A user can discover, configure and verify every supported setting.
- Settings persist correctly and are reflected across the application.
- Session expiry/revocation/recovery is tested end-to-end.

### Phase 4 — Domain data, event and persistence foundation
**Goal:** Ensure every important action has a durable, traceable source of truth.

Tasks:
- Normalize domain entities and relationships; document ownership and retention.
- Add transactional service boundaries, idempotency keys and concurrency controls where needed.
- Establish migration discipline, seed/version strategy, backup/restore and data integrity checks.
- Implement a versioned activity/evidence event schema with provenance and correlation IDs.
- Define attachment/artifact storage, metadata, size/type limits, lifecycle and cleanup.
- Test SQLite local mode and PostgreSQL production mode, including isolation and migration compatibility.

Exit gate:
- Core user workflows survive reload, session restart and retry without duplicate or lost side effects.
- Every private record has explicit ownership enforcement.
- Migrations and restore tests pass.

### Phase 5 — Model gateway and AI quality engineering
**Goal:** Make every configured model useful, measurable, reliable and cost-aware.

Tasks:
- Create provider-neutral model gateway with model registry and capability metadata (context, modalities, tool calling, structured output, streaming, limits, region, cost and data policy).
- Support configurable providers and local runtimes via adapters; do not hardwire product logic to one vendor.
- Implement task-aware routing: classify task complexity, risk, latency budget, context size and privacy requirement; route to an eligible model.
- Add fallback chains, timeout/cancellation, retry with backoff/jitter, circuit breaker, rate limits, concurrency limits and budget guardrails.
- Add prompt templates/versioning, structured schemas, tool contracts, response validation and refusal/error handling.
- Implement context assembly: relevance ranking, token budgeting, recency, provenance, deduplication and summarization with source retention.
- Build an evaluation harness with representative datasets for chat, tutoring, reasoning, coding, planning, extraction, tool use and grounded answers.
- Track task success, factuality/grounding, tool correctness, schema validity, latency p50/p95/p99, tokens, cost, failure rate and user feedback.
- Use model-specific prompt/adaptation only when eval demonstrates improvement. No unsupported assertion of parity with ChatGPT advanced models.
- Add optional local inference for privacy/offline/low-cost workflows when target hardware and model quality support it.

Exit gate:
- Every model-dependent feature identifies selected model, fallback and failure mode.
- Quality and latency are benchmarked against a declared baseline.
- Critical tasks meet defined eval thresholds before model rollout.
- Cost, privacy and availability policies are enforced and observable.

### Phase 6 — Memory, knowledge graph and retrieval
**Goal:** Build trustworthy, user-controlled context and knowledge retrieval.

Tasks:
- Memory types: episodic, semantic, procedural, preference and project context, each with provenance and confidence.
- Capture policy, user confirmation/consent, deduplication, correction, expiry, deletion and audit.
- Hybrid retrieval: lexical BM25 + embeddings + metadata filters; add reranking only when evaluation supports it.
- Chunking, document parsing, OCR, citations, source versioning and extraction provenance.
- Context graph linking goals, skills, lessons, projects, evidence, decisions and companions.
- Retrieval eval: recall@k, precision@k, MRR/nDCG, citation correctness, stale-source rate and answer grounding.
- Prevent prompt injection from retrieved content and enforce access boundaries.

Exit gate:
- Users can inspect, correct and delete stored memory.
- Retrieved answers cite valid source chunks.
- Retrieval and memory quality meet declared benchmark thresholds.

### Phase 7 — Personal AI kernel and conversation experience
**Goal:** Deliver reliable conversational workflows.

Tasks:
- Conversation CRUD, search, archive, export, branching where supported, attachments and source citations.
- Streaming responses, cancellation, regenerate, retry, partial failure recovery and conversation continuity.
- Tool calls shown transparently with permissions and execution status.
- User feedback and response-quality telemetry with privacy controls.
- Deterministic fallbacks clearly labelled; no fake model-generated capability claims.

Exit gate:
- Critical chat journeys work across reloads, long sessions, errors and provider outages.
- Context, citations and tool outputs are inspectable.

### Phase 8 — Companion system and Companion Creator
**Goal:** Make companions persistent, configurable and genuinely useful.

Tasks:
- Companion lifecycle: create, configure, preview, test, version, activate, pause, export/archive and delete.
- Identity/personality/role, instructions, memory scope, knowledge sources, allowed tools, permissions and escalation policy.
- Companion-specific model routing, evaluation suite and cost budget.
- Conversation continuity, task handoff, proactive suggestions with consent and cross-module context.
- Companion catalogue with clear capability/permission labels.
- Import/export schema and migration strategy for companion definitions.

Exit gate:
- A user can create a companion, test its behaviour, grant/revoke permissions and inspect its activity.
- Companion outputs are evaluated against its declared role.
- No tool or memory access exceeds configured scope.

### Phase 9 — Agent runtime and automation orchestration
**Goal:** Build controlled, observable, recoverable agent execution.

Tasks:
- Typed agent registry, capability manifests, tool schemas and least-privilege allowlists.
- Plan decomposition, dependency graph, validation, approval checkpoints and risk classification.
- Durable job queue, worker lifecycle, leases, retries, cancellation, timeout, dead-letter handling and idempotent side effects.
- Human-in-the-loop approvals for publishing, payments, account changes, destructive operations and external writes.
- Sandboxed execution for code/tools; resource quotas and network/filesystem boundaries.
- Execution trace, inputs/outputs, artifacts, model/tool versions, costs and audit events.
- Multi-agent coordination only where it has a measurable benefit; avoid agent proliferation.
- Agent evals for task completion, tool selection, safety, recovery and cost.

Exit gate:
- Jobs recover after process restart without duplicate side effects.
- Every action is permission-checked and auditable.
- Cancellation, retry, failure and approval paths are tested.

### Phase 10 — Academy curriculum and CSE knowledge system
**Goal:** Deliver rigorous, structured and verifiable learning.

Tasks:
- Map curriculum from programming foundations through algorithms, DS, DBMS, OS, networks, COA, software engineering, architecture, distributed systems, security, AI/ML and advanced specializations.
- Add prerequisites, outcomes, concept maps, lesson versions, source references and difficulty.
- Lessons must include intuition, formal definition, diagrams, worked examples, counterexamples, implementation, complexity, exercises and common misconceptions.
- Include university/exam-oriented study support as a mode, not the only learning mode.
- Source quality, attribution, date and confidence must be recorded for researched content.
- Provide instructor/mentor review workflows for authored content.

Exit gate:
- Curriculum coverage and prerequisites are inspectable.
- Lessons are reviewed, sourced and versioned.
- Learning progress is not misrepresented as mastery.

### Phase 11 — Quizzes, games, challenges and adaptive practice
**Goal:** Convert knowledge into durable skill.

Tasks:
- Question bank with difficulty, learning objective, answer rationale, distractor rationale and source provenance.
- Quiz types: MCQ, multi-select, short answer, code, debugging, design and scenario-based decision.
- Semantic/open-response grading must be calibrated and labelled advisory until validated; human review for high-stakes judgement.
- Adaptive practice based on verified evidence, spaced retrieval, interleaving and non-punitive refreshers.
- Games with explicit learning objective, rules, state, scoring, save/resume and accessibility.
- Challenges with hidden tests, visible constraints, hints, progressive disclosure, feedback and editorial.
- Anti-cheating and answer-leak controls appropriate to a personal learning environment.

Exit gate:
- Assessment correctness is independently tested.
- Games and quizzes persist state and explain outcomes.
- Mastery requires independent evidence, not lesson completion or XP.

### Phase 12 — 3D learning, simulations and visual intelligence
**Goal:** Use 3D only where it improves comprehension or interaction.

Tasks:
- Build a 3D asset pipeline, model catalogue, metadata, licensing/provenance, versioning and optimized delivery.
- Interactive models for algorithms, data structures, memory layout, CPU/process scheduling, networking, database indexing, distributed systems and architecture where pedagogically justified.
- Controls: orbit, pan, zoom, reset, focus, annotation, step-through, compare, accessibility text equivalent and touch support.
- Simulation state must correspond to the underlying algorithm/system model; visuals cannot be decorative lies.
- LOD, texture compression, instancing, lazy loading, GPU/memory budgets and graceful low-end fallback.
- Record interaction and learning evidence only with appropriate consent.

Exit gate:
- Every model has a learning objective, correct underlying model, accessible alternative and tested interactions.
- Frame time, memory and load performance meet target-device budgets.

### Phase 13 — Character Studio, 3D companion and voice
**Goal:** Finish the companion's visual/audio lifecycle.

Tasks:
- Authored high-quality character assets, consistent rig and animation library.
- Facial blendshapes/morph targets, expressions, gestures, blink, idle/talk states and emotion-to-animation mapping.
- Voice profiles, TTS/STT adapters, interruption/barge-in, audio streaming and alignment.
- True phoneme/viseme alignment where supported; clearly label estimated timing otherwise.
- Blender generation/export pipeline, GLB validation, FFmpeg render/export, retry and cleanup.
- Avatar performance budgets, reduced-motion mode, non-3D fallback and user controls.

Exit gate:
- Real exported asset renders correctly on target browsers/devices.
- Audio lifecycle, interruption, animation synchronization and fallback are tested.
- No starter rig/procedural avatar is represented as final authored art.

### Phase 14 — Engineering Arena and CSE practical labs
**Goal:** Teach practical software engineering and systems thinking.

Tasks:
- DSA tracks, problem bank, hidden tests, editor, language runtimes and complexity analysis.
- Debugging labs, code review, API design, DB design, testing, CI/CD, Git, Linux, networking and architecture labs.
- Safe code execution with non-root containers, read-only source, network denial by default, CPU/memory/process/time quotas, image pinning and cleanup.
- Multi-file project execution, compiler diagnostics, test reports and artifact persistence.
- Interview modes, timed practice and explanation-based review.
- Add reproducible lab environments and versioned toolchains.

Exit gate:
- Sandbox security negatives pass on target infrastructure.
- Assessments are deterministic/reproducible and outputs persist.
- No host execution fallback.

### Phase 15 — OSS Explorer and Performance Engineering Lab
**Goal:** Make real open-source software a hands-on engineering classroom.

Tasks:
- Repository explorer for code tree, architecture, dependency graph, issues, PRs, commits, releases, tests and contribution rules.
- Issue archaeology and regression selection; teach how to reproduce a bug from a public report.
- Benchmark workbench: representative workload, environment capture, warmup, repetitions, variance, confidence and baseline storage.
- Profiling labs: CPU, heap, allocation/GC, I/O, database, network, lock contention, frontend render and build performance.
- Integrate tools where practical: Linux perf, eBPF/bpftrace, flame graphs, OpenTelemetry, Prometheus/Grafana, k6/Locust and database explain plans.
- Compare OSS libraries/frameworks/databases/runtimes with controlled workloads and version/config/hardware records.
- Teach optimization loop: measure → profile → hypothesize → change → remeasure → regression test → document.
- Generate evidence artifacts: scripts, profiles, flame graphs, benchmark reports, ADRs, tests and upstream patch/PR.
- Respect license, project governance, security policy and contribution etiquette.

Exit gate:
- A learner can reproduce an OSS issue, identify a measured bottleneck, implement a change, demonstrate improvement without regression and prepare a credible contribution.
- Benchmark methodology and environment are reproducible.

### Phase 16 — Enterprise Problems and Business Decision Lab
**Goal:** Develop business-level problem-solving judgement.

Tasks:
- Build curated case library from credible public postmortems, incident reports, advisories, benchmarks, engineering blogs, public issue trackers and case studies.
- Each case stores source URL, publisher, date, version, context, impact, constraints, uncertainty and attribution.
- Problem taxonomy: reliability, scaling, latency, capacity, cost, DB contention, consistency, migrations, security, privacy, compliance, cloud economics, vendor lock-in, legacy modernization, technical debt, deployment, supply chain, DR, observability and org coordination.
- Case workflow: problem framing → stakeholder map → business impact → evidence gathering → hypotheses → root cause → alternatives → cost/risk analysis → decision memo → implementation/simulation → measured validation → residual risk → communication.
- Support multiple organizational scales and incomplete information.
- Include role play: engineer, SRE, architect, product manager, security lead, CTO/CFO and incident commander.
- Score reasoning quality, evidence use, assumptions, trade-offs, measurement and communication—not one fixed answer.
- Include mentor/agent critique, hints, rubric, reflection and transfer problem.
- Never fabricate incidents, company metrics or internal practices.

Exit gate:
- Every published case is sourced and reviewed.
- Learners produce defensible decision artifacts and can explain trade-offs.
- Case outcomes are measured through rubrics and reviewed examples.

### Phase 17 — Project Forge, mission control and evidence manager
**Goal:** Turn learning and problem-solving into real engineering output.

Tasks:
- Project lifecycle: idea, brief, requirements, stakeholders, architecture, milestones, tasks, repository, files, builds, tests, releases and retrospective.
- Mission orchestration with explicit deliverables and dependency-aware task progression.
- Project workspaces with Monaco, terminal/sandbox adapter, preview, test runner, logs, API explorer and architecture canvas as appropriate.
- Evidence manager with immutable provenance metadata: project, artifact type, source commit, test run, benchmark environment, timestamp, author, review status and lineage.
- Evidence bundles for courses, challenges, business cases, OSS contributions and projects.
- Review rubric: correctness, maintainability, security, performance, usability, documentation and reproducibility.
- GitHub sync/publishing with partial failure recovery, idempotency and explicit confirmation.

Exit gate:
- A project can be taken from brief to tested deliverable with traceable evidence.
- Evidence cannot be silently fabricated or detached from its source.
- Publishing and sync recover safely from partial failures.

### Phase 18 — Overall Journey Companion and growth intelligence
**Goal:** Connect all modules into a coherent personal journey.

Tasks:
- Goal decomposition, baseline skills, prerequisites, milestone graph and realistic plan.
- Recommend next action using evidence, time budget, interests, prerequisites, recency and confidence.
- Link recommendation to a real lesson, challenge, case, OSS issue or project task.
- Track practice, assessments, reviewed evidence, retention and portfolio quality separately.
- Weekly/monthly review, reflection, bottleneck detection and plan adaptation.
- Explain why a recommendation was made and allow user correction.
- Predictive ML only after adequate longitudinal data, offline evaluation, calibration and drift monitoring.

Exit gate:
- Full goal → recommendation → lesson/case → assessment → evidence → project → review → next action journey works.
- Recommendations are explainable and not presented as certainty.
- No fake mastery or unsupported prediction.

### Phase 19 — Creator Studio and social account handlers
**Goal:** Enable safe, reliable content creation and authorized publishing.

Tasks:
- Draft editor, assets, version history, review workflow, scheduling and content calendar.
- Provider connection lifecycle, OAuth scopes, token encryption/refresh, connection health and disconnect guidance.
- Per-provider capabilities and limits; preview target format before publishing.
- Explicit confirmation, idempotency, retry, rate limits, duplicate detection and publication reconciliation.
- Support only provider-approved actions; track app review and permission dependencies.
- Analytics import only when scopes and APIs permit; label estimates and missing data.
- Include accessibility, media validation, upload progress and recovery.

Exit gate:
- Each enabled provider passes test/private account end-to-end tests.
- Publishing is never implied by a local status toggle.
- Token revocation and partial failures are documented and recoverable.

### Phase 20 — Daily OS, workspace and productivity
**Goal:** Provide a reliable personal operating layer.

Tasks:
- Goals, tasks, boards, calendar/schedule, reminders, notes, feed and activity capture.
- Finite high-signal technology feed with source attribution, freshness, deduplication and transparent ranking.
- Recurrence, timezone correctness, snooze, retry and notification preferences.
- Offline/connection state and sync conflict handling where offline use is supported.
- Daily planning, review and focus analytics based on actual activity.

Exit gate:
- User can plan, execute, review and recover work without losing data.
- Feed claims are sourced and stale content is labelled.

### Phase 21 — Business, earning and financial workflows
**Goal:** Teach and support responsible business operations without overstating compliance.

Tasks:
- Opportunity research, service/product planning, pricing, unit economics, proposals and client/project tracking.
- Personal ledger, invoice lifecycle, subscriptions and payment-provider adapters where enabled.
- Currency-safe minor-unit arithmetic, tax fields only with jurisdiction-specific verified requirements, reconciliation and audit.
- Test-mode payment flows, signed webhooks, replay protection, refunds and dispute/error handling.
- Clear distinction between learning simulations, personal finance tracking and regulated accounting/payment services.

Exit gate:
- Financial arithmetic, state transitions and webhooks are tested for replay and concurrency.
- Live money movement remains disabled until provider and legal/operational prerequisites are satisfied.

### Phase 22 — Integration and extension platform
**Goal:** Connect tools without creating unsafe or brittle coupling.

Tasks:
- Typed integration registry, capability metadata, permission scopes and health status.
- Webhooks with signature verification, replay protection, idempotency and dead-letter/retry handling.
- API versioning, quotas, timeout policies, provider error mapping and audit.
- Integration test harness with sandbox/test accounts.
- Document unsupported capabilities and provider approval dependencies.

Exit gate:
- Every integration has a clear contract, permission model, test strategy, failure mode and operator guide.

### Phase 23 — Analytics, experimentation and ML intelligence
**Goal:** Improve product and learning outcomes through validated measurement.

Tasks:
- Event taxonomy and privacy-safe telemetry.
- Product analytics: workflow completion, errors, latency, retention and feature usefulness.
- Learning analytics: retrieval, practice, assessment, retention and evidence quality.
- Controlled experiments with hypotheses, guardrails, sample size, confidence and rollback.
- ML lifecycle: data quality, baseline, train/validation/test separation, leakage checks, calibration, fairness, drift, monitoring and rollback.
- Explainable recommendations; no model score treated as objective truth.

Exit gate:
- Metrics have definitions and provenance.
- Models outperform simple baselines on held-out data and have monitored failure modes.
- Experiments are reproducible and reversible.

### Phase 24 — Security, privacy, trust and safety
**Goal:** Protect user data, credentials, execution and consequential actions.

Tasks:
- Threat modelling per domain and integration.
- Authentication/session security, principal isolation, authorization tests and secret management.
- Encryption in transit/at rest, key rotation, OAuth lifecycle and secure recovery.
- Input validation, SSRF/CSRF/XSS protections, upload scanning/limits, dependency/supply-chain controls.
- Sandbox escape resistance, egress controls, resource exhaustion protection and image provenance.
- Prompt injection, tool misuse, data exfiltration and model output validation controls.
- Consent, retention, export, deletion, audit and privacy UX.
- Dependency scanning, SBOM, signed builds where practical, vulnerability response and independent penetration testing.

Exit gate:
- Security tests and independent review findings are resolved or explicitly risk-accepted.
- Data rights and settings work end-to-end.
- High-risk tools fail closed.

### Phase 25 — Reliability, performance and operations
**Goal:** Make the platform observable, fast, recoverable and maintainable.

Tasks:
- SLOs for availability, latency, error rate and critical workflows.
- Structured logs, traces, metrics, correlation IDs and redaction.
- Frontend Core Web Vitals, bundle budgets, lazy loading and rendering performance.
- Backend profiling, query plans, indexes, connection pooling and concurrency tests.
- Queue/worker durability, scheduler leases, backpressure and graceful shutdown.
- Rate limiting, circuit breakers, retries, timeouts and load shedding.
- Database backups, off-host storage, restore drills, migration rollback and disaster recovery.
- Capacity and cost models, alert routing, incident playbooks and postmortems.
- Performance regression gates in CI for critical paths.

Exit gate:
- Defined SLOs meet targets under representative load.
- Restore drill and incident simulation pass.
- Performance changes are supported by reproducible measurements.

### Phase 26 — Full UI/UX refinement and accessibility acceptance
**Goal:** Bring every screen and component to one polished standard.

Tasks:
- Review every route at agreed desktop/tablet/mobile viewports.
- Pixel/spacing alignment, typography hierarchy, content density, icon consistency, focus order and visual rhythm.
- Remove dead controls, duplicate cards, placeholder copy and inconsistent interaction patterns.
- Validate transitions, micro-interactions, loading skeletons, empty/error states, toast timing and modal focus trapping.
- Test keyboard-only, screen readers, zoom, contrast, touch targets and reduced motion.
- Optimize 3D/canvas-heavy screens and provide low-motion/low-power fallbacks.
- Run screenshot regression and human design review for every major route.

Exit gate:
- No known critical visual defects, misalignment, clipping or inaccessible primary workflows.
- All components comply with the design system and interaction contracts.
- UI performance remains within budgets.

### Phase 27 — Cross-module end-to-end acceptance
**Goal:** Verify the product as one connected system.

Mandatory journeys:
1. **Learning:** goal → recommendation → course → lesson → visualization → quiz/challenge → verified evidence → skill update → next action.
2. **Enterprise problem:** sourced case → stakeholder/impact analysis → investigation → root cause → options → decision memo → simulation/fix → measured validation → retrospective.
3. **OSS performance:** repository → issue archaeology → local reproduction → benchmark → profile → optimization → regression test → upstream contribution → evidence portfolio.
4. **Engineering project:** project brief → architecture → tasks → code → sandbox build/test → benchmark → review → evidence → portfolio.
5. **Companion:** create companion → configure model/memory/tools → permission review → conversation/task → inspect execution and audit → revise companion.
6. **3D/voice:** select/create character → load asset → animate → voice interaction → interruption → accessible fallback.
7. **Creator:** draft → edit → review → connect provider → preview → confirm → publish → reconcile provider result.
8. **Account/settings:** configure privacy/model/appearance → revoke session/integration → export/delete data → verify result.
9. **Daily operations:** plan → schedule → reminder → complete → review → next action.
10. **Business workflow:** opportunity → proposal/invoice → test payment → webhook reconciliation → ledger summary.

Exit gate:
- Browser E2E and API integration tests pass on clean environment.
- Every journey is tested for success, failure, retry, cancellation and permission denial where applicable.
- Evidence is captured and linked to the release candidate.

### Phase 28 — Production release and post-release governance
**Goal:** Release only when the complete product is supportable.

Tasks:
- Production environment parity, HTTPS, secrets, DB migrations, provider credentials and runtime dependencies.
- Real browser/device smoke tests and accessibility checks.
- Docker/Blender/FFmpeg/TTS/OAuth/payment tests where enabled.
- External monitoring, alerting, backups and restore verification.
- Independent security review, privacy review and operational readiness review.
- Release notes, known limitations, rollback plan, incident contacts and user documentation.
- Staged rollout, health monitoring and post-release regression checks.
- Establish ongoing roadmap intake, user feedback, issue triage and quarterly architecture review.

Exit gate:
- All mandatory gates pass; no critical/high unresolved release blocker.
- Release is reversible and monitored.
- Unsupported features are hidden or clearly marked unavailable, not represented as finished.

---

## 4. Engineering strategy: how AI quality will be achieved

"Every model as efficient as ChatGPT's advanced models" is a quality target, not a claim that can be guaranteed by choosing a library or writing a prompt. Different models have different reasoning, context, tool-use, multimodal and latency capabilities. DHritii must deliver the best verified outcome for each task.

### 4.1 Recommended architecture
- **Model gateway:** one typed interface for hosted and local providers.
- **Task router:** classify request intent, risk, complexity, modality, privacy and latency/cost budget.
- **Capability registry:** know which model supports tools, JSON schema, vision, audio, long context and streaming.
- **Context engine:** retrieve only relevant memories/documents/projects with provenance and token budgets.
- **Tool runtime:** typed schemas, allowlists, permission checks, approvals and idempotency.
- **Evaluation service:** task-specific golden sets, regression tests and human feedback.
- **Observability:** model/version, prompt version, tool trace, latency, token usage, cost, errors and quality signals.
- **Fallback policy:** alternate model or deterministic workflow; never silently fabricate model output.
- **Local inference:** use when privacy, offline operation or cost justifies it and hardware/quality benchmarks pass.

### 4.2 Candidate approaches (choose by evidence)
- RAG: lexical BM25 + dense embeddings + metadata filters; rerank only if measured lift justifies latency/cost.
- Long-term memory: explicit user-controlled memory plus retrieval; avoid stuffing entire history into every prompt.
- Planning: bounded plans, dependency graphs, typed artifacts and validation; use multi-agent collaboration only when it beats a simpler single-agent baseline.
- ML recommendations: begin with transparent rules/baselines; introduce supervised or contextual models only with enough high-quality labelled data.
- Fine-tuning: consider only after prompt, retrieval, tool, routing and data-quality improvements are evaluated; fine-tune on licensed/consented data with held-out evals.
- Caching: semantic or exact caching only for safe, non-sensitive, context-stable tasks with invalidation rules.
- Python: use typed schemas, async I/O for I/O-bound work, process isolation for CPU-bound/untrusted work, profiling before optimization, bounded concurrency, connection pooling and robust resource cleanup.
- Automation: event-driven workflows, durable queues, idempotency, retries/backoff, dead-letter queues, cancellation and audit trails.
- Model selection: compare quality, latency p95, cost per successful task, privacy and availability—not benchmark leaderboards alone.

### 4.3 Model quality gates
For each critical task define:
- Dataset and representative cases.
- Baseline model/system and expected output schema.
- Correctness/grounding/tool-use rubric.
- Safety and permission-negative tests.
- Latency/cost budgets.
- Human review sampling.
- Regression threshold and rollback plan.

No model is "advanced-quality" for DHritii until it passes the task's evaluation. Report limitations honestly.

---

## 5. UI quality contract

Every feature must include design and engineering work in the same delivery tranche. Backend-complete with an unfinished UI is not phase completion; a polished UI with fake data is not phase completion.

### 5.1 Visual system
- Liquid Glass is a coherent system: layered translucent surfaces, restrained blur, subtle specular borders, depth, light response and semantic contrast.
- Use a defined palette, spacing scale, type scale, radii, elevation and grid. No arbitrary one-off values without an explicit exception.
- Each major workspace may have a distinct visual identity, but shared controls, typography and interaction language must remain consistent.
- Visual hierarchy must prioritize task and information over decoration.

### 5.2 Component contract
Every component documents:
- Purpose and anatomy.
- Sizes/variants.
- Default, hover, focus-visible, pressed, selected, disabled, loading, success, warning and error states where relevant.
- Keyboard interaction and accessible name/role/state.
- Responsive behaviour and touch target.
- Motion and reduced-motion behaviour.
- Empty/loading/error/recovery behaviour.
- Data contract and test IDs.

### 5.3 Motion contract
- Use motion to communicate hierarchy, state change, continuity and feedback.
- Prefer transform/opacity; avoid layout-thrashing animation.
- Define durations/easing centrally; no random per-component timing.
- Respect `prefers-reduced-motion`; provide immediate state transitions when requested.
- Avoid excessive parallax, blur, auto-playing effects and motion that harms readability or performance.
- Test at target refresh rates and lower-end devices.

### 5.4 Visual acceptance
- Screenshot review at desktop 1440px, laptop 1280px, tablet 768px and mobile 390px (plus responsive intermediate widths).
- No overlap, clipped text, broken alignment, accidental overflow or unstable layout shift.
- Check 100%, 125%, 150% and 200% zoom.
- Verify keyboard focus, screen-reader labels, contrast, touch and reduced motion.
- Visual regression diffs require human review; snapshots alone do not certify quality.

---

## 6. Business problem-solving and OSS learning standards

### 6.1 Evidence quality
Every real-world case must record original source, author/publisher, date, URL, source type, context, impact, known constraints, confidence and what is not known. Prefer primary engineering postmortems, official advisories, repository issues/PRs, benchmark methodology and published design docs. Do not invent company incidents or metrics.

### 6.2 Case-study rubric
Score:
1. Problem framing and scope.
2. Stakeholder/customer/business impact.
3. Evidence quality and assumptions.
4. Hypothesis quality and diagnostic method.
5. Root-cause reasoning.
6. Alternative solutions and trade-offs.
7. Cost/risk/reversibility.
8. Implementation quality.
9. Measurement and validation.
10. Residual risk and communication.

### 6.3 Performance lab rubric
- Workload is representative and documented.
- Baseline and environment are reproducible.
- Profiling identifies a measured bottleneck.
- Change is causally linked to the hypothesis.
- Repeated measurements report variance and tail latency.
- Correctness/security are not regressed.
- Before/after artifacts and scripts are saved.
- Conclusion includes limitations and when the optimization would not apply.

### 6.4 Learning hacks as explicit curriculum
Teach and practise:
- Minimal reproducible example.
- Binary search over regressions.
- Read call stacks and hot paths.
- Trace a request end-to-end.
- Architecture mapping before code changes.
- Issue/PR archaeology.
- Deliberate practice and spaced retrieval.
- Interleaving across problem types.
- Debugging journal and hypothesis log.
- Benchmark notebook and decision record.
Each technique includes when to use it, a guided lab, a transfer task and common failure modes.

---

## 7. Work item and delivery format

Every implementation task must have a stable ID and the following fields:

- Phase / module / feature.
- User outcome and problem statement.
- Current verified state and evidence.
- Target behaviour and non-goals.
- Dependencies and blocked-by links.
- UI specification and affected components.
- API/service/data/migration changes.
- AI/model/automation approach where relevant.
- Security/privacy/performance considerations.
- Acceptance criteria (observable and testable).
- Unit, integration, E2E, visual, accessibility and runtime tests.
- Documentation and operator impact.
- Rollback/migration strategy.
- Owner, PR, exact commit SHA and CI run links.
- Completion state and verification date.

Use small, coherent PRs, but do not fragment one user outcome into disconnected partial claims. Each feature tranche must include backend + UI + tests + docs + evidence as appropriate.

---

## 8. Definition of Done and status model

### 8.1 Statuses
- **Absent:** no implementation.
- **Placeholder:** static UI, fake data, dead action or demo-only behaviour.
- **Scaffolded:** structure exists but meaningful workflow is not complete.
- **Partial:** some behaviour works, required path remains incomplete.
- **Implemented:** specified behaviour exists with persistence, validation and failure handling.
- **Tested:** required automated tests pass on the exact commit.
- **Integrated:** end-to-end dependencies and actual UI/API/data flow work together.
- **Runtime-verified:** exercised in the target runtime/device/provider environment.
- **Production-ready:** security, accessibility, performance, operations, backup/recovery and release gates pass.

A feature can carry multiple evidence labels, but never skip a state without proof. "Implemented" must not be inferred from a component existing or an endpoint returning 200.

### 8.2 Per-feature completion checklist
A task is not complete until all applicable checks pass:
- User story and acceptance criteria satisfied.
- Real data and persistence; reload/restart behaviour verified.
- Frontend UI complete, responsive and aligned with design system.
- Loading, empty, error, retry, cancellation and success states implemented.
- API validation, authorization and ownership enforced.
- Transactions, idempotency and concurrency addressed where needed.
- Tests cover success, invalid input, permissions, failure and boundary cases.
- E2E flow proves the user can finish the task.
- Accessibility and reduced-motion checks pass.
- Performance measured for expensive paths.
- Security/privacy review complete.
- Documentation and settings/operator guidance updated.
- Exact-head CI green; runtime gates independently evidenced.
- No unresolved placeholder, TODO or mocked production path in the scope.

### 8.3 Phase completion
A phase is complete only when:
- All child tasks meet their applicable DoD.
- Dependencies are integrated.
- Phase acceptance journeys pass.
- UI review and tests are attached.
- No unresolved phase blocker remains.
- Documentation and tracker are updated.
- Exact commit SHA is recorded.

### 8.4 Whole-product completion
Whole-product completion requires all 29 phases and all discovered feature inventory items to meet the applicable gates. External credentials, device runtimes, provider approvals and independent audits must be explicitly verified or identified as a release blocker; they cannot be waived by CI.

---

## 9. Initial priority and dependency order

1. Phase 0 truth audit.
2. Phase 1 requirements/architecture and task breakdown.
3. Phase 2 design system foundations, in parallel with Phase 3 settings/identity contracts.
4. Phase 4 data/event foundation.
5. Phases 5–9 AI, memory, chat, companions and agents.
6. Phases 10–13 learning, practice, 3D and voice.
7. Phases 14–16 engineering, OSS performance and enterprise problem-solving.
8. Phases 17–18 project evidence and journey intelligence.
9. Phases 19–23 creator, productivity, business, integrations and analytics.
10. Phases 24–26 security, operations and full UI refinement (security/ops are continuous gates, not end-only tasks).
11. Phases 27–28 integrated acceptance and production release.

Security, accessibility, performance and UI quality are continuous requirements from Phase 0 onward; their dedicated phases provide platform-wide closure and independent evidence, not permission to ignore them earlier.

---

## 10. Automation watch contract

The Companion OS Implementation Watch must use this file as its canonical roadmap and monitor the whole product, not only a fixed set of workstreams.

On every run:
1. Read this roadmap and the latest product/architecture/audit docs.
2. Discover current routes, modules, feature inventory, phase task IDs, PRs, branch heads, issues, exact-head CI, tests and runtime evidence.
3. Reconcile roadmap tasks with actual repository state. New routes/features automatically become inventory items; removed/deferred scope requires a documented product decision.
4. For every claimed completion, inspect implementation and tests, not only PR title, status label or summary.
5. Verify UI + functionality + persistence + error states + accessibility + performance + security + docs for the task, as applicable.
6. Distinguish implementation, integration, runtime and production readiness.
7. Track exact commit SHAs and do not carry CI success across commits.
8. Do not mark tasks complete, change repository files, create PRs, merge, deploy, approve, sign off or remediate issues. This automation is read-only.
9. **Remain completely silent** while any planned task, phase, feature, integration or release gate is incomplete, ambiguous, placeholder-only, scaffold-only or unsupported by evidence. No interim hourly summaries.
10. Notify only when the entire roadmap and dynamically discovered feature inventory meet the whole-product completion rule. The report must link evidence by phase, identify exact verified commits, summarize critical journeys and state any remaining formal approval/sign-off separately.

Hourly checking is a cadence, not a reason to send hourly messages. A quiet run is the correct result when the completion condition is false.

---

## 11. Baseline repository facts and known caution areas

The inspected repository already contains meaningful foundations: React/Vite/TypeScript, FastAPI, SQLAlchemy/Alembic, SQLite/PostgreSQL configuration, Personal AI Kernel, Academy, Daily OS, Engineering Arena, Project Forge, Creator Studio, Agent Runtime, Character Studio, Intelligence Hub, Business/financial workflows, integrations and Security Operations. Existing documentation also explicitly identifies runtime-gated and incomplete areas.

Examples of boundaries that must remain visible until independently verified:
- Optional model adapters and deterministic fallbacks do not prove advanced-model parity.
- The companion documentation describes a renderer foundation/starter asset; authored character quality and runtime animation/viseme QA remain gates.
- A procedural avatar or static GLB viewer is not a complete companion experience.
- Course/lesson completion is not verified mastery; open-response keyword coverage is not semantic grading.
- A successful frontend deployment does not prove backend/provider workflows.
- Credential-gated OAuth, publishing and payments need real test-account verification.
- Docker CI does not replace target-host sandbox hardening and runtime verification.
- Local sequential agent checkpoints do not prove durable distributed orchestration.
- A personal ledger does not prove statutory accounting or tax compliance.
- A passing CI suite does not prove accessibility, performance, backups, restore, monitoring or independent security review.
- README navigation and feature descriptions are discovery inputs, not proof of working capabilities.

This baseline is not a substitute for Phase 0. Re-audit at the exact branch/commit used for execution.

---

## 12. First execution deliverables

Before broad feature implementation begins, produce:
1. Complete route/component/API/data/integration inventory.
2. Feature state matrix with repository evidence.
3. Placeholder/dead-control/disconnected-flow register.
4. User journey maps and gap analysis.
5. Architecture and data-flow diagrams.
6. UI design system audit and screenshot baseline.
7. AI/model evaluation baseline and provider capability matrix.
8. Security/privacy/performance risk register.
9. Dependency graph and task-level backlog for every phase.
10. Phase 0 audit report with recommended implementation sequence.

**Do not call the platform complete because this roadmap exists.** The roadmap is the execution contract; completion is earned by implementation and evidence.
