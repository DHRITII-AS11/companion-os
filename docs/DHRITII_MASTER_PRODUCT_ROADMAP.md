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


---

# Appendix A — Complete curriculum, lesson-content and practice-platform specification

This appendix is normative. The Academy is not a list of course names or a collection of short AI-generated summaries. It must become a structured, deeply authored learning environment comparable in instructional completeness to strong reference/tutorial platforms, while combining progressive practice, interactive visual learning, a contextual companion tutor and an integrated coding workspace.

Reference patterns researched for this design:
- W3Schools: topic-oriented tutorials, editable runnable examples, exercises, quizzes, challenges and practice problems.
- freeCodeCamp: sequenced curriculum, lectures, workshops, labs, reviews, quizzes, coding challenges and project-based certification paths.
- LeetCode: ordered topic/problem study plans and progressive interview practice.
- Brilliant: concept-first interactive learning, visual explanations, guided paths and tutor hints that support reasoning rather than reveal answers.

Use these as interaction and pedagogy references, not as content to copy. DHritii must create original explanations, examples, questions and projects; respect third-party copyright and licenses. Reference sites: W3Schools (https://www.w3schools.com/), freeCodeCamp (https://www.freecodecamp.org/), LeetCode (https://leetcode.com/), Brilliant (https://brilliant.org/).

## A1. Academy information architecture

The hierarchy must be navigable and persisted at this granularity:

**Domain → Learning Path → Course → Module/Unit → Topic → Subtopic/Lesson → Concept/Section → Example/Lab → Practice Set → Assessment → Project → Evidence**

Every node has a stable ID, title, short purpose, level, prerequisites, estimated effort, learning outcomes, tags, version, source references, content status, assessment links and next/previous relationships.

A learner must be able to:
- Browse the full curriculum map without being forced into a linear course.
- See recommended prerequisites and why a topic is locked or recommended.
- Resume the exact lesson, code state and question attempt.
- Search across course, topic, concept, glossary, code example and question.
- Bookmark, annotate, take notes and revisit a concept.
- Select text or a term and ask the Companion to explain it in the current lesson context.
- Switch between guided learning and reference mode.
- View progress by lesson, topic, module, course, path and skill outcome.
- Download/export personal notes and evidence where supported.
- Report a content error or unclear explanation.

Do not create a crowded dashboard. Use a clean course overview, readable lesson workspace, collapsible topic outline, compact progress indicators and contextual right-side help panel. On mobile, panels become drawers/sheets and the lesson remains the primary focus.

## A2. Required content contract for EVERY topic

No topic is considered authored merely because a title and paragraph exist. Each topic must contain the applicable elements below, with explicit reason when an element is genuinely not relevant:

1. **Purpose and outcomes:** what the learner will understand/build and where it is used.
2. **Prerequisite check:** required prior concepts, a short diagnostic and links to remediation.
3. **Intuition first:** plain-language explanation, analogy where useful, and the real problem the concept solves.
4. **Formal explanation:** precise definitions, syntax, rules, invariants, formulas and terminology.
5. **Detailed subtopic breakdown:** each subtopic explained independently; do not hide a syllabus inside one giant lesson.
6. **Visual explanation:** diagram, animation, trace table, memory view, network flow, architecture diagram or interactive model where it improves understanding.
7. **Syntax/API reference:** signatures, parameters, return values, constraints, versions and common usage.
8. **Worked examples:** simple → typical → edge case → realistic example, with step-by-step reasoning.
9. **Runnable examples:** editable code or interactive simulation, expected output, explanation and reset.
10. **Dry run / trace:** execution trace, variable state, call stack, memory layout or query plan as relevant.
11. **Complexity and trade-offs:** time/space complexity, resource cost, limitations and alternatives where applicable.
12. **Common mistakes:** compiler/runtime errors, misconceptions, debugging steps and corrected examples.
13. **Practical use:** real application, engineering context or business case.
14. **Guided practice:** fill-in, predict-output, debug-this, modify-example and small implementation tasks.
15. **Independent practice:** ordered questions with difficulty, concepts tested and prerequisite mapping.
16. **Knowledge check:** topic quiz with explanations for correct and incorrect options.
17. **Topic challenge:** a meaningful mini-task or coding problem, not just a recall question.
18. **Summary and glossary:** key takeaways, important vocabulary and related concepts.
19. **Further reading:** vetted documentation/primary references with version/date and attribution.
20. **Mastery gate:** evidence required to unlock the next topic or mark the current topic mastered.

For theory-heavy topics, the runnable exercise can be a simulator, SQL console, shell sandbox, packet visualizer, architecture canvas or interactive question rather than forcing an irrelevant code editor. Every topic still needs an active retrieval check and applied problem.

## A3. Canonical lesson authoring template

Each lesson should be authored in this sequence, adjusted only when the pedagogy requires it:

- Learning objective and estimated time.
- Prerequisite map and a short readiness check.
- "Why this matters" real-world motivation.
- Concept explanation in small sections, one idea at a time.
- Formal model / syntax / rules.
- Diagram or interactive visualization.
- Worked example with each step explained.
- Editable "Try it" example and reset-to-start.
- Guided exercise with progressive hints.
- Common bugs and misconception check.
- Practical application / mini-lab.
- Topic quiz.
- Ordered coding/practice challenge.
- Reflection: explain the concept in your own words.
- Summary, glossary and references.
- Mastery criteria and next recommended lesson.

Content must be technically reviewed, versioned and internally consistent. For code, test every example in the declared language/runtime version. For theory, verify formulas, diagrams and terminology. Do not let an LLM silently publish unreviewed content into the canonical curriculum.

## A4. Complete core curriculum map

This is the minimum curriculum coverage. Phase 0 and Phase 10 must expand every bullet into a topic/subtopic tree and lesson backlog, including prerequisites, examples, assessments and references. The map is intentionally broad; each language or framework track must be internally complete rather than shallowly name-dropping technologies.

### Path 1 — Programming foundations and problem-solving

**1.1 Computing and programming foundations**
- What a program is; source code, compiler, interpreter, assembler and runtime.
- Binary, decimal, hexadecimal, character encoding, Unicode and data representation.
- Algorithms, pseudocode, flowcharts, input/process/output, state and decomposition.
- Variables, constants, literals, identifiers, types, operators and expressions.
- Console input/output, formatting, comments and documentation.
- Errors: syntax, compile-time, runtime, logical and resource errors.
- Debugging fundamentals, tracing, assertions and test cases.

**1.2 Language foundations — C++, Java and Python**
- Separate complete language paths; do not blend syntax or runtime semantics.
- C++: translation units, compilation/linking, types, references, pointers, arrays, strings, functions, overloads, namespaces, structs/classes, constructors/destructors, RAII, const correctness, templates, STL containers/iterators/algorithms, exceptions, smart pointers, move semantics, memory ownership, build tooling and modern C++ standards.
- Java: JVM/JRE/JDK, primitive/reference types, operators, control flow, methods, arrays, strings, classes, constructors, packages, access modifiers, inheritance, interfaces, generics, collections, streams, lambdas, exceptions, I/O, concurrency basics, garbage collection, JVM memory model, build tools and testing.
- Python: interpreter/virtual environments, indentation, types, numeric/string/collection types, control flow, functions, scope, modules/packages, comprehensions, iterators/generators, decorators, exceptions, file/path handling, typing, dataclasses, object model, context managers, standard library, pip/project packaging, async basics and testing.
- Language comparison: value/reference semantics, mutability, memory management, runtime model, performance and idiomatic use.
- Standard library / STL / Collections topic-by-topic with runnable examples and problem sets.

**1.3 Problem-solving patterns and mathematical foundations**
- Read and restate problem; identify input/output/constraints.
- Examples, edge cases, invariants and brute-force baseline.
- Decomposition, abstraction, pattern recognition and pseudocode.
- Number systems, divisibility, primes, GCD/LCM, modular arithmetic, logarithms and bit operations.
- Counting, combinatorics, permutations, combinations, recurrence and basic probability.
- Complexity analysis: time/space, best/average/worst case, Big-O, Omega, Theta, amortized analysis and trade-offs.
- Debugging strategy, test design, boundary testing and proof of correctness.

### Path 2 — Data Structures and Algorithms (DSA)

Every DSA family must have concept lessons, visualizer, implementation in selected languages, complexity comparison and a strictly ordered question ladder.

**2.1 Arrays and strings**
- Memory layout, indexing, traversal, update, insertion/deletion costs.
- Static/dynamic arrays, multidimensional arrays, prefix sums and difference arrays.
- String representation, encoding, immutability, frequency tables and character processing.
- Two pointers, fast/slow pointers, sliding window, subarrays/substrings and interval merging.
- Matrix traversal, rotation, transpose and search.
- Problems progress from traversal/counting → update/search → prefix/frequency → two pointers → fixed/variable windows → matrix patterns.

**2.2 Linked lists**
- Nodes, references/pointers, head/tail, traversal and invariants.
- Singly, doubly and circular linked lists.
- Insert/delete/search, reverse, middle, cycle detection, merge and intersection.
- Dummy/sentinel nodes and pointer manipulation.
- Progress from node traversal → insertion/deletion → reverse → slow/fast pointers → merge → cycle/intersection → design problems.

**2.3 Stacks, queues and deques**
- LIFO/FIFO, operations, array/list implementations and complexity.
- Circular queue, deque, monotonic stack and monotonic queue.
- Expression parsing/evaluation, balanced delimiters, next greater/smaller element, histogram and sliding-window maximum.
- Progress from push/pop simulation → bracket validation → expression evaluation → monotonic patterns → advanced applications.

**2.4 Hash maps and sets**
- Hash functions, collisions, load factor, buckets, resizing and expected/worst-case complexity.
- Map/set APIs, frequency counting, membership, grouping and deduplication.
- Two-sum family, prefix-sum hashing, longest consecutive sequence and anagram grouping.
- Teach collision/security caveats and deterministic alternatives where relevant.

**2.5 Trees**
- Terminology, representation, traversals, recursion and iterative traversal.
- Binary trees, BST operations/invariants, balanced trees, AVL rotations, heaps/priority queues, tries and segment/Fenwick trees at appropriate advanced levels.
- Height/depth, diameter, path sums, lowest common ancestor, serialization, construction and validation.
- Progress from tree vocabulary/DFS traces → traversals → recursive properties → BST operations → heaps → tries → range-query structures.

**2.6 Graphs**
- Directed/undirected, weighted/unweighted, adjacency list/matrix, degree and components.
- BFS, DFS, visited-state design, cycle detection and connected components.
- Topological sorting, DAG shortest paths, Dijkstra, Bellman-Ford, Floyd-Warshall, minimum spanning trees (Prim/Kruskal), union-find/DSU, bipartite checks and strongly connected components.
- Progress from graph representation → traversal → components/cycles → topological order → shortest paths → MST → advanced graph patterns.

**2.7 Algorithmic paradigms**
- Sorting/searching: linear/binary search, lower/upper bound, insertion/selection/merge/quick/heap/counting/radix sort and stability.
- Recursion, call stack, base cases, recurrence and backtracking.
- Divide and conquer, greedy proof/exchange argument, intervals and scheduling.
- Dynamic programming: state, transition, base case, order, memoization, tabulation, space optimization, 1D/2D, knapsack, subsequence, grid, interval and tree DP.
- Bit manipulation, XOR, masks and bitset techniques.
- Advanced patterns: monotonic structures, sweep line, meet-in-the-middle and offline queries where appropriate.

**2.8 DSA assessment and interview path**
- Topic-wise ladders: foundation, basic application, pattern recognition, mixed medium, advanced and interview simulation.
- Mixed cumulative reviews so learners cannot pass by memorizing one pattern.
- Every problem records prerequisite concepts, target pattern, difficulty, expected complexity, hidden tests, edge cases, hints and editorial.
- Do not expose advanced problems before prerequisite skills have been taught or diagnosed as already mastered.

### Path 3 — Object-Oriented Programming and software design foundations

- Classes/objects, state/behaviour, constructors, destructors/finalizers where language-appropriate.
- Encapsulation, abstraction, inheritance, composition and polymorphism.
- Interfaces, abstract classes, generics, overloading/overriding and dynamic dispatch.
- Exception handling, resource management and immutability.
- SOLID principles with both good and bad code examples.
- Coupling/cohesion, dependency inversion and composition over inheritance.
- UML class/sequence/state diagrams.
- Design patterns: Factory, Abstract Factory, Builder, Singleton (including pitfalls), Adapter, Decorator, Facade, Proxy, Strategy, Observer, Command, State, Template Method and Iterator.
- Refactoring, code smells, clean code and testability.
- Practical LLD exercises: Parking Lot, Library, Elevator, Splitwise, Vending Machine, Notification service and rate limiter.
- Each design exercise includes requirements, assumptions, class model, sequence, edge cases, tests and extension discussion.

### Path 4 — Core computer science theory

**4.1 Discrete mathematics and probability**
- Logic, predicates, sets, relations, functions, induction, recurrence and proof methods.
- Graph theory, trees, combinatorics, permutations, combinations and probability.
- Random variables, expectation, variance, distributions and statistical intuition.
- Applications to algorithms, cryptography, networks and ML.

**4.2 DBMS and SQL**
- Database purpose, relational model, schemas, keys, constraints and ER modelling.
- Functional dependencies, normalization 1NF/2NF/3NF/BCNF and denormalization trade-offs.
- SQL DDL/DML/DCL/TCL, filtering, sorting, grouping, joins, subqueries, CTEs, views, window functions, set operations and indexes.
- Transactions, ACID, isolation levels, locks, MVCC, deadlocks and concurrency anomalies.
- B/B+ trees, query planning, EXPLAIN, indexing strategy and optimization.
- Replication, sharding, partitioning, backup/restore and migrations.
- NoSQL models: document, key-value, wide-column and graph; MongoDB and Redis fundamentals.
- Practical SQL console with schema, seeded data, query execution, result grid, explain plan and reset.

**4.3 Operating systems**
- Kernel/user mode, system calls, interrupts and boot process.
- Processes, threads, context switching, scheduling and synchronization.
- Mutexes, semaphores, monitors, condition variables and race conditions.
- Deadlocks: conditions, prevention, avoidance and detection.
- Memory hierarchy, allocation, paging, segmentation, virtual memory, page replacement and TLB.
- Filesystems, permissions, inodes, journaling and I/O.
- IPC, pipes, sockets, signals, shell and process tools.
- Virtualization and containers.
- Labs: scheduling simulator, page replacement visualizer, synchronization simulator and shell exercises.

**4.4 Computer networks**
- Network models, OSI/TCP-IP, encapsulation and packet flow.
- Ethernet, MAC, ARP, IP, subnetting, CIDR, routing and NAT.
- TCP handshake/teardown, reliability, congestion and flow control; UDP trade-offs.
- DNS, DHCP, HTTP versions, HTTPS, TLS, certificates and WebSockets.
- REST, APIs, proxies, load balancers, CDN and caching.
- Routing concepts, firewalls and network security foundations.
- Labs: subnet calculator, packet walkthrough, HTTP inspector and client/server socket exercises.

**4.5 Computer organization and architecture**
- Binary arithmetic, signed representation, Boolean algebra and logic gates.
- Combinational/sequential circuits, registers, ALU and control unit.
- Instruction formats, addressing modes, ISA, assembly and instruction cycle.
- CPU datapath, pipelining, hazards and branch prediction.
- Cache hierarchy, locality, mapping, replacement and coherence basics.
- Main memory, virtual memory interface, interrupts, DMA and I/O.
- How source code compiles, links, loads and executes on hardware.
- Interactive datapath, cache and pipeline visualizers.

**4.6 Software engineering and SDLC**
- Requirements, user stories, use cases and acceptance criteria.
- Waterfall, iterative, Agile, Scrum and Kanban.
- Architecture/design, estimation, planning, risk and technical debt.
- Testing levels, test design, regression, integration, system and acceptance testing.
- Code review, versioning, release, maintenance and incident/postmortem.
- Documentation, collaboration and professional engineering ethics.

### Path 5 — System design and architecture

**5.1 Low-level design**
- Requirements decomposition, entities, interfaces, class diagrams and sequence diagrams.
- SOLID, composition, patterns, error handling, concurrency and extensibility.
- LLD case studies: Parking Lot, Splitwise, Elevator, URL shortener core, inventory and notification systems.
- Code implementation and unit tests in the selected language.

**5.2 High-level design**
- Client/server, monolith/modular monolith/microservices and service boundaries.
- Scalability, availability, reliability, latency, throughput and capacity planning.
- Load balancing, caching, CDN, database replication/sharding/partitioning.
- SQL vs NoSQL selection, consistency, CAP/PACELC concepts and transactions.
- Message queues, event-driven architecture, Kafka/RabbitMQ, streams and backpressure.
- API gateways, service discovery, distributed tracing and observability.
- Rate limiting, idempotency, retries, circuit breakers and bulkheads.
- Security, privacy, disaster recovery, multi-region and cost modelling.
- Case studies: URL shortener, chat, feed, file storage, notification, ride matching and video delivery.
- Every HLD problem must include requirements, estimates, architecture diagram, data model, API contracts, bottlenecks, trade-offs and failure scenarios.

### Path 6 — Full-stack software development

**6.1 Web foundations**
- Internet/browser basics, URLs, DNS, HTTP request/response and browser rendering.
- HTML semantic structure, forms, validation, accessibility, metadata and modern APIs.
- CSS cascade, specificity, box model, layout, Flexbox, Grid, responsive design, variables, animation and architecture.
- JavaScript fundamentals, DOM, events, modules, arrays/objects, functions, scope, closures, prototypes, classes, promises, async/await, fetch, error handling and browser storage.
- TypeScript types, interfaces, generics, narrowing, utility types and project configuration.
- Browser DevTools: DOM/CSS inspection, network, console, breakpoints, performance and memory profiling.

**6.2 Frontend engineering**
- React fundamentals, components, props/state, hooks, forms, routing, context, data fetching and error boundaries.
- Rendering, reconciliation, memoization, state management and component architecture.
- Accessibility, responsive UX, design systems, testing and performance.
- Next.js routing, rendering strategies, server/client components, data loading, caching and deployment concepts.
- Build a sequence of small pages, interactive applications and one capstone product.

**6.3 Backend engineering**
- HTTP/API design, REST, validation, serialization, pagination, filtering and versioning.
- Choose complete backend tracks: Node.js/Express, Python/FastAPI or Django, Java/Spring Boot.
- Routing, services, repositories, dependency injection and application structure.
- Authentication, authorization, sessions, JWT, OAuth/OIDC and secure password handling.
- SQL integration, migrations, transactions, caching, background jobs and file uploads.
- WebSockets, streaming, rate limiting, logging, observability and deployment.
- API documentation, OpenAPI/Swagger, contract tests and Postman collections.

**6.4 Git and GitHub**
- Repository, working tree, staging, commits, branches, merge/rebase and conflict resolution.
- Remote, fork, clone, pull/push, tags, releases and semantic versioning.
- Pull requests, review, issues, labels, project boards and contribution workflow.
- GitHub Actions, CI checks, secrets and release automation.
- Practical labs intentionally introduce safe conflicts and recovery.

### Path 7 — DevOps, cloud and modern infrastructure

- Linux filesystem, shell, pipes, redirection, permissions, users/groups, processes, signals, services, logs, SSH and Bash scripting.
- Docker images/containers, Dockerfile, layers, volumes, networks, Compose, registries and security.
- CI/CD concepts, GitHub Actions, test/build/deploy stages, artifacts, environments, secrets and rollback.
- Cloud fundamentals and provider-neutral concepts: compute, object/block storage, networking, IAM, databases, serverless, monitoring and cost.
- AWS/GCP/Azure service mapping labs; avoid teaching only vendor-specific memorization.
- Kubernetes fundamentals: pods, deployments, services, config/secrets, ingress, probes, autoscaling and observability.
- Infrastructure as Code, environment management, TLS, DNS, reverse proxies and deployment strategies.
- Observability: logs, metrics, traces, dashboards, alerts and SLOs.
- Labs: deploy a service, containerize an app, create a pipeline, inspect logs, roll back a deployment and estimate cloud cost.

### Path 8 — Testing, security and professional tooling

- Unit, integration, contract, E2E, acceptance, load, stress, soak and chaos testing.
- Test design, boundary values, equivalence partitions, property-based and mutation testing.
- API testing with Postman and OpenAPI/Swagger.
- Browser DevTools and debugger workflows.
- Web security: authentication/session flaws, access control, XSS, CSRF, SQL injection, SSRF, CORS, file upload, secrets and dependency risks.
- OWASP Top 10 and secure coding labs in intentionally vulnerable isolated environments.
- Cryptography basics: hashes, MACs, symmetric/asymmetric encryption, signatures, TLS and key management.
- Figma/design fundamentals: layout, spacing, typography, color, components, auto-layout, responsive handoff and design-to-code.
- Tool labs must teach safe, legal and authorized usage only.

### Path 9 — AI, data and specialized career tracks

**9.1 Data analytics and data science**
- Data types, collection, cleaning, missing values, transformation and quality.
- Descriptive statistics, probability, sampling, hypothesis testing and confidence intervals.
- Excel/spreadsheets, SQL analytics, Pandas, NumPy and Matplotlib.
- Visualization, dashboards, Power BI/Tableau concepts and storytelling.
- Data pipelines, reproducibility, notebooks and privacy.

**9.2 AI/ML engineering**
- Linear algebra, calculus intuition, probability, statistics and optimization.
- Supervised/unsupervised learning, regression, classification, clustering, trees, ensembles and evaluation.
- Train/validation/test split, cross-validation, leakage, regularization, bias/variance and calibration.
- NumPy/Pandas/scikit-learn practical labs.
- Neural networks, backpropagation, CNNs, sequence models and transformers.
- NLP, embeddings, tokenization, semantic search, RAG, reranking and vector databases.
- LLM APIs, structured outputs, tool use, evaluation, safety and inference cost.
- Deployment, monitoring, drift and responsible AI.

**9.3 Cybersecurity**
- Networking and OS prerequisites, threat modelling and security principles.
- Cryptography, identity/access control, secure coding and web security.
- Vulnerability assessment and ethical testing in isolated authorized labs.
- OWASP Top 10, logging, incident response, forensics basics and secure operations.
- Defensive labs and remediation reports; no unauthorized exploitation.

**9.4 Mobile development**
- Android fundamentals with Kotlin/Java, lifecycle, UI, storage, networking, permissions and testing.
- iOS fundamentals with Swift, lifecycle, UI, persistence, networking and testing.
- Cross-platform Flutter or React Native track.
- Accessibility, performance, secure storage, signing and release workflows.
- Build and test progressively larger mobile applications.

### Path 10 — Placement and career readiness
- Quantitative aptitude: arithmetic, ratios, percentages, averages, profit/loss, time/work, speed/distance, interest, probability, permutations/combinations and data interpretation.
- Logical reasoning: series, arrangements, syllogisms, directions, coding-decoding, puzzles and analytical reasoning.
- Verbal ability: comprehension, grammar, vocabulary, sentence correction and communication.
- Interview DSA plans ordered by prerequisites and patterns.
- CS core interview revision for DBMS, OS, CN, OOP, COA and software engineering.
- Resume/portfolio, project explanation, behavioural interviews, mock interviews and communication.
- Role-specific paths for SDE, backend, frontend, full-stack, data, ML, security, mobile and DevOps.

## A5. Topic-to-problem sequencing engine

A topic must never present a random list of questions. Each problem has:
- Problem ID, title, statement, examples, constraints and input/output contract.
- Difficulty and estimated effort.
- Required concepts, prerequisite topic IDs and intended pattern.
- Expected baseline and optimized complexity.
- Hidden/public test cases, edge-case tags and scoring rubric.
- Hint ladder, editorial, alternative approaches and related problems.
- Language/runtime compatibility and starter-code template.
- Attempts, submissions, test outcomes and learner reflection.

Recommended sequence for a new concept:
1. **Readiness probe:** one tiny diagnostic, not a graded surprise.
2. **Predict:** explain or predict a small example/output.
3. **Trace:** complete a dry-run table or visual trace.
4. **Fill the gap:** complete missing lines or expressions.
5. **Modify:** change a working example to satisfy one new requirement.
6. **Debug:** locate and fix a seeded bug.
7. **Implement:** solve a direct, single-concept problem.
8. **Vary constraints:** add edge cases or change input size/constraints.
9. **Recognize pattern:** solve a problem where the learner must identify the technique.
10. **Combine:** integrate current and previously mastered concepts.
11. **Timed/interview:** solve independently under a declared time budget.
12. **Transfer:** apply the concept to a realistic project or unfamiliar domain.

The next rung unlocks only after the learner demonstrates the current rung's criteria. Repeated failure triggers a targeted prerequisite lesson or simpler variant, not an arbitrary lockout. A learner who passes a diagnostic may test out of already-mastered material, but must provide evidence; do not force repetitive beginner exercises.

### A5.1 Hint ladder and editorial policy
- Hint 0: restate the goal and clarify constraints.
- Hint 1: point to relevant concept/prerequisite.
- Hint 2: suggest an observation or invariant.
- Hint 3: suggest a pattern or data structure without giving full code.
- Hint 4: outline algorithm steps and edge cases.
- Hint 5: pseudocode or partial implementation.
- Full editorial: explanation, proof/intuitive correctness, complexity, code and alternatives.
- Companion should ask what the learner tried and where they are stuck before escalating hints when appropriate.
- Never reveal hidden tests or answer code prematurely.
- Record hint usage separately from correctness; do not punish learners for seeking help.
- After an editorial, assign a near-transfer problem to check genuine understanding.

## A6. Integrated coding environment — LeetCode-style, but lesson-aware

For coding subjects, the learning workspace must contain a real editor and execution/assessment loop. Do not build a decorative Monaco editor with a fake Run button.

### Editor layout
- Problem/lesson statement and constraints.
- Code editor with syntax highlighting, language selector, starter code and reset.
- Run sample tests and see stdout/stderr/compiler diagnostics.
- Submit against hidden tests with clear pass/fail summary and failing case category (without leaking hidden input).
- Test case panel, custom input, output diff and execution status.
- Console/terminal where appropriate; file tree for multi-file tasks.
- Complexity notes, solution history and attempt timeline.
- Resizable panes, keyboard shortcuts, accessible controls and mobile fallback.

### Language/runtime support
- Runtime adapters by language, pinned compiler/interpreter versions, dependency policy and reproducible environments.
- Initial priority: C++, Java, Python, JavaScript/TypeScript and SQL; expand only when the sandbox, test harness and teaching content are ready.
- DSA requires real compilation/execution for each supported language, not syntax-only checks.
- SQL environment requires isolated database/schema, seeded datasets, query timeout and result inspection.
- Frontend lessons need safe live preview with isolated origin/sandbox; HTML/CSS/JS must not execute with privileged app credentials.
- Shell/Linux labs use a restricted disposable container or VM, not the API host.
- Theory courses use domain-specific simulators instead of a forced general-purpose compiler.

### Execution security and reliability
- Run untrusted code outside the API process and host filesystem.
- Non-root identity, read-only source mounts, no network by default, seccomp/capability restrictions, CPU/memory/PID/disk/time quotas and output limits.
- Ephemeral per-run workspace, process cleanup, pinned images, audit logs and concurrency quotas.
- Hidden tests and expected outputs stay server-side.
- Prevent cross-user data leakage, filesystem traversal, container escape and resource exhaustion.
- Add negative security tests and target-host verification; Docker unit tests alone do not prove production isolation.
- Explain compiler/runtime errors in learner-friendly language without fabricating a fix.

### Assessment behaviour
- Separate Run (visible sample/custom tests) from Submit (full hidden assessment).
- Return structured feedback: compile error, runtime error, timeout, memory limit, wrong answer, partial pass or accepted.
- For wrong answer, show the smallest useful public counterexample where safe; do not disclose hidden tests.
- For performance tasks, report time/space limits and measured runtime carefully; avoid misleading cross-machine comparisons.
- Support resubmission, language changes, saved drafts and attempt history.
- Assessment engine must be deterministic for fixed runtime/version and test suite.

## A7. Contextual Companion Tutor inside every learning surface

The Companion is a learning guide embedded in the current task, not a floating chatbot that ignores the learner's context.

### Selected-text and selected-word explanation
- User selects a word, sentence, code symbol, formula, diagram label or paragraph and invokes "Explain".
- Companion receives the exact selection, surrounding sentence/paragraph, current topic/subtopic, learning objectives, prerequisite state and relevant approved lesson sources.
- Provide a concise definition first, then a deeper explanation, a concrete example and why it matters in this lesson.
- Offer modes: simpler words, deeper technical detail, example, analogy, translate, compare, show code, show diagram and quiz me.
- For code selection, explain syntax, types, data flow, side effects, complexity and likely pitfalls where relevant.
- For formula selection, define every symbol, units, assumptions and a worked substitution.
- For ambiguous terms, explain the meaning in the current subject context rather than generic dictionary meaning.
- Preserve the original lesson position; explanations open in a side panel/popover and can be closed without losing progress.
- User can pin explanation to notes, ask a follow-up, hear it via TTS or return to the exact selection.
- Keyboard, touch and screen-reader users need equivalent controls; do not make text selection the only way to invoke the feature.

### Socratic help and learner-state awareness
- Detect whether the learner is reading, attempting, debugging or reviewing.
- Ask one focused question at a time when diagnosing a misconception.
- Use the current problem, learner code, compiler output and visible test summary only when permission and privacy rules allow.
- Give progressive hints; do not jump directly to a full solution.
- Explain why a submitted approach fails, distinguish conceptual vs syntax vs edge-case vs complexity errors, and recommend the smallest useful remediation.
- After help, give a similar but not identical question to verify transfer.
- Show source references for factual course explanations; mark uncertain/advisory model-generated guidance.
- Never claim code has run unless the sandbox result proves it.

### Companion UI
- Compact "Ask Companion" affordance near lesson text and editor.
- Contextual side panel with current topic/problem context visibly indicated.
- Selected phrase shown as a small quoted context chip, with clear remove/replace action.
- Streaming answer, stop, retry, copy, save-to-notes and feedback controls.
- Hint ladder integrated into problem panel; no giant persistent chat panel covering the lesson.
- On mobile, use a bottom sheet with clear close/return-to-problem behaviour.
- Avoid unsolicited popups, mascot interruptions, excessive animations and competing floating buttons.

## A8. Quizzes, games, labs and project design

### Quizzes
- Question types: single/multiple choice, true/false, ordering, matching, fill-in, output prediction, diagram labelling, SQL query, code trace, short explanation and scenario decision.
- Every question has rationale for correct answer and common distractor explanations.
- Mix current topic with spaced review from prerequisites.
- Randomize equivalent variants, not the underlying learning objective.
- Provide review mode and confidence rating; score alone is not mastery.

### Games and interactive activities
- Use only when a game mechanic teaches or reinforces a learning objective.
- Examples: memory allocation simulator, CPU scheduling challenge, network packet routing, SQL query builder, algorithm race with correctness checks, debugging mystery and architecture trade-off simulation.
- Clear rules, feedback, reset, pause, save/resume, keyboard/touch support and reduced-motion mode.
- Avoid XP farms, noisy leaderboards, arbitrary streak pressure or gamification that distracts from learning.

### Labs and projects
- Each course includes guided labs and independent projects at appropriate scale.
- Projects include brief, requirements, starter repository/files, milestones, tests, rubric, reflection and evidence submission.
- Capstones combine multiple topics and require design decisions, not just copy/paste.
- Project assessment considers correctness, reasoning, maintainability, security, usability, documentation and reproducibility.

## A9. Mastery, progress and adaptive learning

Track separately:
- Content viewed/completed.
- Guided practice attempts.
- Independent problem correctness.
- Hint level used.
- Retention/review performance.
- Transfer problem performance.
- Project evidence and review.
- Confidence/self-explanation.

Mastery should be based on repeated independent evidence over time, with recency and uncertainty. A single quiz score, lesson checkmark, XP count or AI-generated judgement cannot certify mastery. Provide a transparent explanation of why a topic is marked "learning", "practising", "provisional" or "mastered".

Use spaced retrieval and interleaving as scheduling strategies, with learner-controlled reminders. Adaptive models must be evaluated against a simple baseline and must not create opaque or punitive progression barriers.

## A10. Content production, validation and scale

- Define a versioned content schema for domains, paths, courses, modules, topics, sections, examples, exercises, problems, tests, hints, quizzes, references and translations.
- Author content in reviewable source files or a proper CMS workflow; do not hardcode giant lesson blobs into frontend components.
- Build content linting: missing prerequisites, broken links, empty sections, invalid code fences, untested examples, duplicate questions and inaccessible diagrams.
- Add executable example tests per language/runtime; verify outputs in CI.
- Add SQL fixtures and expected query results; verify diagrams/simulations against canonical algorithms.
- Maintain source bibliography and content review date; update version-sensitive content.
- Support draft → technical review → pedagogy review → accessibility review → publish → revision/deprecation.
- AI may draft or explain, but published canonical lessons and answer keys require verification and version control.
- Prioritize complete, coherent learning paths over thousands of shallow pages.
- For each course release, publish a coverage report showing all topic nodes and which content assets/assessments exist.

## A11. Academy acceptance journey

A course is not accepted until a fresh learner can:
1. Find the path and understand its prerequisites and outcomes.
2. Start at the correct level or pass a diagnostic.
3. Read a complete topic lesson with detailed examples and visual aids.
4. Run/edit the lesson example.
5. Select an unfamiliar word or sentence and receive a context-aware explanation.
6. Complete guided exercises and topic quiz.
7. Solve ordered coding questions in the integrated environment where relevant.
8. Receive progressive hints without premature answer leakage.
9. Submit an independent challenge against hidden tests.
10. Review mistakes and attempt a transfer problem.
11. Complete a practical lab/project.
12. Resume later with progress, notes and code drafts intact.
13. See evidence-based skill progress and a justified next recommendation.

The Academy and coding workspace must be visually simple, calm and focused. Do not cram every feature into one screen. The lesson is primary; outline, editor, assessment and companion are contextual tools that appear when needed.


## A12. Decision guidance and tool-selection intelligence

The Academy and Companion must teach learners not only how to perform a task, but also how to choose the right tool, technique, workflow or platform when several valid options exist.

### A12.1. Contextual choice guidance
- At each meaningful decision point, identify the actual goal, constraints, skill level, environment, budget, compatibility, security and expected scale before recommending an option.
- Present the recommended default first, explain why it fits, and state when an alternative would be preferable.
- Compare relevant options on decision criteria such as complexity, performance, cost, maintainability, ecosystem, learning value, portability, reliability and security; omit irrelevant criteria.
- Explain trade-offs and consequences, not just feature lists. Distinguish objectively required choices from preferences and situational choices.
- Provide a practical decision tree or short sequence of steps: what to check, what to choose, how to configure/use it, how to verify the result, and what to do if it fails.
- Never overwhelm a beginner with an exhaustive list when one safe, suitable default is clear. Keep alternatives discoverable and explain why/when to switch.
- Make recommendations transparent and revisable. Show assumptions, uncertainty, version/environment dependencies and any meaningful cost or risk.

### A12.2. Tool and workflow selection coverage
- Teach selection among languages, frameworks, libraries, databases, algorithms, data structures, IDEs/editors, terminals, package managers, build tools, testing tools, API clients, deployment platforms, cloud services and design tools.
- Include realistic scenarios such as choosing SQL vs NoSQL, an array vs linked list, BFS vs DFS, REST vs event-driven messaging, a monolith vs services, a VM vs container, and a CI/CD or cloud deployment approach.
- Explain where a tool belongs in the workflow, what problem it solves, what it does not solve, prerequisites, setup, common failure modes and verification steps.
- Keep guidance version-aware and platform-aware (Windows, Linux, macOS, Android, browser, cloud) where relevant. Avoid stale commands and unsafe copy/paste instructions.
- When a learner is stuck, the Companion should diagnose the current step and environment before proposing a different tool or asking them to switch stacks.

### A12.3. Companion decision coach
- Allow the learner to ask: “Which option should I use here, and why?” from any lesson, lab, project or workflow.
- Use the current task, selected text/code, lesson prerequisites and learner's declared environment as context, with explicit permission boundaries for inspecting files or executing commands.
- Return a recommended path, concise rationale, alternatives with switching conditions, ordered implementation steps, validation checks and rollback/recovery guidance when applicable.
- Teach the decision principle so the learner can make the same choice independently next time; do not turn the product into an unexplained recommendation engine.

## A13. Academy taxonomy and interactive skill-tree roadmaps

Every Academy offering must have a clear category and a navigable, prerequisite-aware roadmap. The roadmap is a first-class learning interface, not merely a static checklist or text outline.

### A13.1. Consistent catalogue taxonomy
- Organize the catalogue as Domain/Category → Learning Path → Course → Subject → Module/Unit → Topic → Subtopic → Lesson → Practice/Lab/Assessment/Project.
- Every course and subject must have category tags, level, learning outcomes, prerequisites, estimated effort, supported languages/tools, assessment types and a versioned coverage status.
- Provide useful catalogue categories, including Programming, DSA & Problem Solving, Core Computer Science, Mathematics, Software Engineering & System Design, Web & App Development, DevOps & Cloud, Data & AI, Cybersecurity, Professional Tools, Aptitude & Career Preparation.
- Support cross-listed subjects without duplicating their canonical content. A topic can belong to multiple learning paths while retaining one canonical identity and shared progress.
- Allow browsing by category, goal, level, technology, role, prerequisite and estimated time. Explain category labels plainly.

### A13.2. Branching, game-like roadmap
- Each subject/course roadmap must render as a visual branching skill tree: prerequisite foundations form the trunk; concepts and skill clusters branch into dependent topics; optional specializations form side branches; capstones sit at meaningful branch endpoints.
- Represent each topic/subtopic as an individually selectable node. Selecting a node opens the exact corresponding lesson, anchored to the selected topic, while preserving roadmap context and a clear return path.
- Show dependency edges, required vs optional nodes, locked/available/in-progress/practised/mastered states, assessment gates and completion evidence. Do not lock unrelated branches unnecessarily.
- Make the tree legible at a glance with progressive disclosure, zoom/pan or level-based navigation, clear labels, accessible list/tree alternative, keyboard navigation and responsive mobile layout. Never rely on color alone to convey state.
- Provide a compact linear outline as an alternative for learners who prefer it, and maintain a breadcrumb such as Category → Path → Course → Subject → Unit → Topic.
- The roadmap must explain why a node is next, what prerequisite it depends on, what skill it unlocks and what evidence is required to complete it.
- Support multiple valid learning routes where dependencies allow them; distinguish recommended sequence from hard prerequisite constraints.
- Persist node position, completed lessons, notes, code drafts, attempts, review due dates and mastery evidence across sessions and devices.

### A13.3. Game progression without shallow gamification
- Use levels, branch unlocks, milestones, quests and capstone gates to make progress understandable and motivating, but unlock based on demonstrated prerequisites and mastery evidence rather than time spent or XP alone.
- Award visible completion for meaningful evidence: independent problem solving, successful labs, retention checks, transfer tasks and projects.
- Permit review and replay of completed nodes; a learner should never lose access to previously learned material because of a failed assessment.
- Provide recovery routes when a learner fails a gate: identify the missing prerequisite, link directly to its lesson and offer targeted practice before retrying.
- Avoid punitive streaks, artificial scarcity, forced linearity and decorative progress systems that misrepresent actual competence.

### A13.4. Roadmap acceptance criteria
- A learner can browse by category, open a course and subject, understand its outcomes and prerequisites, and see the complete topic/subtopic tree.
- Every visible node resolves to its canonical lesson or explicitly marked future content; no dead-end or misleadingly complete node is permitted.
- Selecting any available topic opens the correct lesson and preserves a way back to the same tree position.
- The tree accurately reflects prerequisite dependencies, optional branches, assessments and evidence-backed progress.
- The same topic's completion state remains consistent across the course catalogue, roadmap, lesson view, practice workspace and learner profile.
- Keyboard, screen-reader and mobile users can navigate the same content and progression without depending on the visual tree alone.



## 13. Final roadmap governance and watch-readiness contract

This document is the single canonical scope and completion contract for DHritii Companion OS. It consolidates the product north star, product inventory, 29 execution phases, engineering and UI standards, delivery governance, completion criteria, automation-watch rules and Academy Appendices A1–A13. The watch must not monitor only the Academy or a subset of modules.

### 13.1 Scope integrity
- Phase 0 must reconcile this roadmap against the actual repository at the execution branch and exact commit. Existing code, docs, screenshots, mockups, feature flags and historical completion claims are discovery evidence only—not proof of completion.
- Every discovered route, user-facing action, API, data entity, background job, integration, provider, runtime, setting and advertised capability must map to a stable roadmap task ID and owning phase.
- Every Academy category, learning path, course, subject, module, topic, subtopic, lesson, example, practice set, quiz, lab, project and roadmap node must be inventoried. A course coverage report must show both expected and published content; missing content remains open scope.
- New scope discovered during implementation must be added to the inventory with dependencies and acceptance criteria. Scope may be removed or deferred only through an explicit, dated product decision with rationale and impact; a watch must not silently drop it.
- Shared platform capabilities (identity, persistence, model gateway, permissions, design system, telemetry, security and accessibility) must be tracked once as canonical capabilities and linked to all dependent modules, rather than counted as duplicated implementations.

### 13.2 Required traceability chain
Every work item must maintain this traceability chain:

**Product outcome → Phase → Stable task ID → User journey → Requirements → Implementation paths → Data/API/integration dependencies → Tests → Runtime evidence → UI/accessibility/security review → Exact commit/PR → Status decision.**

If any link is missing or contradictory, the task is not eligible for a completed status. Evidence must be current, directly inspectable and tied to the exact commit and target environment. Screenshots alone, green CI alone, a merged PR alone, endpoint health alone or an AI-generated summary alone are insufficient.

### 13.3 Completion states and blockers
- Track planned, discovered, ready, in progress, blocked, implemented, tested, integrated, runtime-verified and production-ready states without collapsing them into one checkbox.
- Record blocker owner, dependency, impact, first-seen date and resolution evidence. External provider approvals, credentials, physical-device testing, production data migration, restore tests and independent reviews remain explicit gates when applicable.
- Distinguish product defects from unavailable external prerequisites. Neither may be reported as complete; report the exact blocker only in an authorized status/completion report.
- Do not treat a future roadmap item as implemented merely because its design or specification is complete.

### 13.4 Watch success condition
The watch may emit its one final completion notification only when all of the following are true:
1. Phase 0 inventory is reconciled with the live repository and no unexplained scope remains.
2. All 29 phases and all dynamically discovered task IDs are complete under their applicable definitions of done.
3. Every user-visible journey works end-to-end with real data, persistence, authorization and recoverable failure states.
4. Academy coverage is complete at the promised granularity; every published roadmap node opens the correct complete lesson and all required examples, assessments, practice and mastery evidence are verified.
5. Coding, SQL, shell and other execution environments pass both functional and adversarial isolation tests in their target runtime.
6. Contextual Companion help and decision guidance are accurate, permission-aware, grounded in the current task and verified across supported learning/work surfaces.
7. UI acceptance passes across required viewports, keyboard, screen readers, zoom and reduced-motion settings; no critical visual or interaction defects remain.
8. Security, privacy, data lifecycle, backup/restore, performance, reliability, monitoring, incident response and operational readiness gates pass.
9. Exact-head CI and required automated tests are green; independent runtime and human-review evidence is attached where automation cannot prove quality.
10. Release and post-release governance requirements are satisfied, with any formal human approval clearly distinguished from technical completion.

A failed, skipped, stale, flaky, inconclusive or inaccessible-to-the-watch check is not a pass. If evidence cannot be obtained, the state remains unverified and the final notification is withheld.

### 13.5 Final report format
When—and only when—the success condition is met, the watch's final report must include:
- Roadmap version and verified repository/branch/commit.
- Phase-by-phase completion matrix with links to task evidence.
- Newly discovered inventory and how it was reconciled.
- Critical user journeys exercised and target environments/devices.
- Exact-head CI runs, test totals, security/performance/accessibility evidence and production verification.
- Known limitations, accepted risks and any formal human approval still required. Do not describe an outstanding approval as complete.

Until then, the watch remains read-only and silent. This roadmap is not permission for the watch to modify code, create or merge PRs, deploy, approve changes, waive gates or sign off on behalf of the product owner.



## A14. Industry, technology and opportunity intelligence for a CSE learner

### Product problem
A learner may understand programming and computer science but still lack visibility into what companies and engineering teams are building, what problems industries need solved, which technologies are changing, where important technical knowledge is published, and how to turn that information into practical learning or career opportunities. DHritii must bridge this awareness gap instead of assuming the learner already follows the technology industry.

### A14.1. Continuously curated industry and technology radar
Build a high-signal, source-attributed intelligence experience across the Daily OS feed (Phase 20), OSS Explorer (Phase 15), Enterprise Problems Lab (Phase 16), Academy (Phases 10–14) and Journey Companion (Phase 18). Cover, at minimum:
- Company engineering updates, technical blogs, architecture announcements, engineering culture and public technology strategy.
- Product launches, major releases, product changes, deprecations, outages, failures, security incidents and postmortems.
- Google, AWS, Microsoft, Apple, NVIDIA, Meta, OpenAI and other relevant platform/provider announcements, including cloud services, developer tools, APIs, frameworks, SDKs, models and infrastructure.
- Open-source launches, new repositories, significant releases, maintainers' roadmaps, notable issues/PRs, research implementations, novel tools and meaningful community inventions.
- Research papers, benchmarks, standards, protocols, language/runtime releases and technically significant inventions.
- Industry problem signals: reliability, cost, scaling, latency, security, privacy, developer productivity, data infrastructure, AI adoption, accessibility and operational complexity.
- Startup and enterprise problem statements, public RFPs/challenges, hackathons, internships, student programs, open-source contribution opportunities and other legitimate entry points when reliably sourced.

### A14.2. Beginner-first explanation and context
Every feed item must answer, in understandable language:
1. What happened? What is new, changed, launched, broken or proposed?
2. Who published it, when, and where is the primary source?
3. What does the technology/product/concept actually do?
4. Why does it matter to developers, companies, users or the wider industry?
5. What problem does it solve, and what trade-offs, limitations or risks does it introduce?
6. What background knowledge should a CSE student learn first?
7. What can the learner do next: read a lesson, run a lab, inspect a repository, reproduce a benchmark, solve a related problem or build a small project?

Define unfamiliar terminology inline and link it to canonical Academy lessons. Distinguish facts, company claims, analyst interpretation, community opinion and DHritii-generated explanation. Never assume the learner already knows the company, product category, architecture or business context.

### A14.3. From industry signals to practical learning and opportunities
- Map each relevant update to affected domains, technologies, roles, skills, prerequisites and Academy topic IDs.
- Explain what a company or engineering team appears to need using public evidence such as job descriptions, engineering posts, issue trackers, product requirements, incident reports and published roadmaps. Label inferences as inferences; do not claim access to confidential company needs.
- Translate a signal into a skill gap and a beginner-accessible learning sequence, including prerequisite lessons and a realistic estimate of effort.
- Recommend practical next actions: a small reproducible experiment, portfolio project, benchmark, bug reproduction, documentation improvement, good-first-issue contribution or a deeper case study.
- Show legitimate pathways into the ecosystem: official internships, student developer programs, hackathons, open-source contribution guides, mentorship programs, public challenges and entry-level role skill expectations, with eligibility and deadlines verified where possible.
- Connect opportunities to the learner's current skill evidence and interests without promising employment, acceptance, income or access.
- Allow a learner to save an item to a research board, follow a company/technology/repository, create a learning goal, or convert an item into a Project Forge task with provenance preserved.

### A14.4. Source quality, freshness and editorial integrity
- Prefer primary sources: official engineering blogs, product/release notes, cloud provider announcements, security advisories, incident postmortems, standards bodies, research papers, public repositories and official opportunity pages.
- Use reputable secondary reporting only for context or discovery; link back to the original source whenever available.
- Store publisher, canonical URL, publication/update date, retrieval date, affected product/version, source type and confidence/provenance.
- Deduplicate syndicated stories and repeated announcements; group follow-ups into a timeline rather than flooding the feed.
- Label rumours, previews, experimental features, beta releases, GA releases, deprecations and confirmed incidents distinctly.
- Clearly distinguish an outage from a vulnerability, a product failure from a product discontinuation, and an announcement from general availability.
- Never fabricate company updates, metrics, job openings, project health, product capabilities or causal explanations. If facts are uncertain or sources conflict, say so.
- Respect robots, API terms, rate limits, licensing, attribution and privacy. Do not scrape private systems or imply access to internal company information.

### A14.5. Relevance and digest experience
- Provide a concise daily briefing and a deeper weekly industry review, with learner-controlled frequency, categories, followed entities and quiet hours.
- Prioritize relevance to the learner's stage, Academy progress, selected career interests, technologies followed and active projects; explain why an item was recommended.
- Offer filters for company, domain, technology, event type, source, date, difficulty and opportunity type.
- Separate urgent security/reliability advisories from ordinary news; support severity and action-needed labels only when justified by authoritative sources.
- Provide short summaries first and expandable technical/business analysis on demand. Avoid an infinite-scroll feed designed only for engagement.
- Preserve bookmarks, notes, read state, source links and user corrections across devices.

### A14.6. Industry learning workflows
- **Understand a company:** what it builds, its products/platforms, public engineering stack, user/customer problems and verifiable public technology direction.
- **Understand a launch:** what changed, prerequisites, availability, pricing/limits where published, migration impact, alternatives and a safe hands-on trial.
- **Learn from a failure:** timeline, impact as reported by sources, technical causes, contributing factors, mitigations, lessons and remaining uncertainty; connect to a Phase 16 case exercise.
- **Explore an invention/project:** inspect its repository or paper, license, maturity, maintenance signals, setup, architecture and reproducible demo; connect to Phase 15.
- **Find what to learn next:** map market/engineering signals to skill demand, role expectations and a prerequisite-aware Academy skill-tree route.
- **Act on an opportunity:** verify eligibility and deadline from the official page, prepare a relevant project/contribution and track application or participation without guaranteeing outcomes.

### A14.7. Acceptance criteria
- A CSE learner with no prior industry awareness can open a briefing and correctly explain the basic context, what happened, why it matters and where the primary evidence lives.
- Every factual item has source attribution and dates; stale, speculative or disputed items are visibly labelled.
- A meaningful subset of items maps to canonical Academy lessons, OSS repositories, enterprise cases or Project Forge actions with working destinations.
- The system can explain why an item is relevant and what prerequisite knowledge the learner lacks.
- Company needs and career opportunities are grounded in public evidence and clearly separated from DHritii's interpretation.
- The feed is deduplicated, controllable, accessible, responsive and useful without requiring constant consumption.
- Daily/weekly digests, bookmarks, follows, read state and converted actions persist correctly.
- No fake jobs, invented product announcements, unsupported company claims or misleading mastery/career promises appear in the experience.



## A15. AI Learning Reels, Talking Companions and Multimedia Creator Pipeline

### Product outcome
Reading is not the only effective learning mode. DHritii must turn high-value knowledge from the Academy, industry radar, open-source ecosystem and verified public sources into short, engaging, accessible audiovisual lessons. The Feed Intelligence Agent discovers and ranks material; a production pipeline creates original, reviewable AI-generated learning media; animated/talking companion characters can present the content; and the learner can move directly from a reel into a full lesson, lab, project or opportunity. The feed is a purposeful learning channel, not an infinite entertainment feed.

### A15.1. Feed Intelligence Agent and discovery scope
- Discover relevant public information from official company/product/engineering blogs, release notes, cloud-provider announcements, public documentation, security advisories, incident postmortems, public GitHub repositories/releases/issues/PRs, research papers, standards, reputable technology publications, public community discussions and authorized social-media sources.
- Cover the complete Academy taxonomy: programming, DSA, OOP, DBMS/SQL/NoSQL, OS, networking, COA, mathematics, software engineering, architecture/system design, web/mobile, testing, security, Linux, Git, Docker, CI/CD, cloud, data, AI/ML, analytics, cybersecurity, professional tools, aptitude/career and future approved subjects.
- Detect useful concepts, coding patterns, debugging techniques, developer hacks, workflows, framework/library releases, product launches, API/SDK changes, cloud updates, model releases, OSS inventions, notable contributor work, project launches, benchmarks, vulnerabilities, outages, failures, postmortems, internships, hackathons, student programs and contribution opportunities.
- Use official APIs, RSS/Atom, public feeds and permitted page access. Respect provider terms, robots directives, rate limits, copyright, attribution and privacy. Do not bypass login, paywalls, access controls or platform restrictions; do not scrape private content. Social ingestion must use authorized APIs/exports or otherwise permitted access.
- Store canonical URL, source/publisher, author where available, published/updated/retrieved timestamps, product/repository/version, source type, topic tags, rights/usage notes, confidence and evidence snippets. Deduplicate and cluster follow-ups into timelines.
- Rank by educational value, source reliability, freshness, relevance to learner interests/skill gaps, practical usefulness, novelty and opportunity deadline. Explain recommendations and allow topic/difficulty/frequency controls.
- Distinguish confirmed facts, publisher/company claims, community discussion, secondary reporting and DHritii-generated interpretation. Label rumours, beta/preview/GA/deprecated states and unverified claims.

### A15.2. Reel formats and editorial design
Create vertical short-form videos primarily 30–120 seconds, with shorter clips or longer lesson segments only when pedagogically justified. Formats include:
- Concept in a minute: intuition, visual, example and takeaway.
- Code/DSA pattern: problem signal, pattern recognition, short trace, complexity intuition and practice prompt.
- Developer hack/workflow: practical shortcut, command, tool workflow or debugging technique with prerequisites and safety notes.
- Tech update: what launched/changed, what it does, why it matters, who it affects and what to try.
- Open-source spotlight: project/contributor, problem solved, demo, maturity/license/maintenance caveats and beginner contribution route.
- Failure/postmortem story: verified context, high-level timeline, root-cause lessons and mitigations; no invented facts.
- Opportunity spotlight: official opportunity, eligibility, deadline, skills, preparation route and source link; verify status before publication.
- Quiz/challenge reel and compare/choose reels explaining trade-offs and scenario-specific recommendations.

Every reel needs one clear learning objective, truthful hook, logical beginning-middle-end, primary takeaway, correct terminology, readable pacing, source/attribution card and direct next action. Avoid clickbait and unrelated idea-stacking.

### A15.3. AI video production pipeline
- Research brief: validate source material, context, dates, claims, prerequisites and rights/attribution.
- Instructional script: target learner level, objective, narration, on-screen text, scene timing, examples and source notes.
- Technical review: verify code, commands, formulas, versions, API behaviour, algorithm traces and opportunity details against primary sources or executable tests where possible.
- Storyboard: composition, visuals, animation, diagrams, code snippets, captions, transitions and timing per scene.
- Asset generation: original illustrations, diagrams, charts, code visualizations and approved supporting media. Never present synthetic UI as a real product screenshot or synthetic events as documentary footage.
- Voice/audio: natural intelligible narration, technical-term pronunciation dictionary, consistent loudness, clean audio, suitable pacing, optional quiet background music, and voice/language/speed controls. Provide captions and transcripts.
- Character presentation: selected companion/avatar speaks with synchronized expressions, mouth/viseme animation, gestures and scene-aware reactions. Also support non-character narration and visual-only modes. Do not imply a real person's identity or clone a real person's voice without explicit rights and consent.
- Render vertical 9:16 by default, with optional landscape/square variants; generate poster, captions, transcript, source card and accessible metadata.
- QA factuality, source validity, pronunciation, subtitle timing, legibility, crop safety, lip-sync, pacing, rendering artefacts, accessibility and playback on target devices. Reject defective content.
- Store source manifest, script version, assets, model/tool versions, render settings, reviewer state and final artifact. Support draft, queued, published, corrected, withdrawn and expired states.

### A15.4. Talking companion characters
- Provide a curated cast of original companion presenters with distinct but restrained visual styles, voices, pace and teaching roles. Uploaded visual references inform a friendly, polished, stylized illustrated/anime-inspired direction; they are inspiration, not a mandate to copy a real identity.
- Let learners choose a presenter or no character. Keep presenter secondary to lesson visuals and examples.
- Support natural TTS, phrase/word-level captions, technical pronunciation, voice/language/speed selection, pause/replay and transcript mode.
- Avatar animation supports lip-sync/visemes, expressions, gestures and idle states without distracting movement. Provide static-avatar and audio-only fallbacks.
- Maintain character appearance and voice consistency across scenes/episodes. Voice cloning or recognizable real-person likeness requires explicit rights/consent and separate safety review; default to original synthetic voices.

### A15.5. Personalized learning feed and navigation
- Build a vertical swipe feed with pause, replay, mute, captions, playback speed, save, permitted share/export, report/correct, not-interested, follow topic/presenter and source-details controls.
- Show duration, difficulty, topic/category, freshness, content type and why recommended.
- Link directly to exact Academy lesson/topic, coding challenge, repository, primary announcement, lab/project or official opportunity.
- Preserve place/playback state. Track watched, partially watched, saved and completed separately; reel views never equal topic mastery.
- Offer “go deeper” to full explanation, references, transcript, interactive diagram, sandbox or project. Allow too-basic/too-advanced feedback.
- Include quiet hours, daily time budget, category filters, autoplay toggle, reduced motion, captions preference and no compulsive streak/engagement manipulation.

### A15.6. Original content creation workspace
- Extend Creator Studio with AI-assisted multimedia authoring inspired by strong AI artifact workflows: start from a topic, source bundle, prompt, lesson, repository or opportunity and create a structured brief, script, storyboard, diagram, explainer, narrated video, slide-style visual, interactive demo or companion-presented reel.
- Provide editable sections/scene cards; revise script, facts, code, visuals, voice, captions, pacing and presenter independently. Regenerate selected sections where possible.
- Support non-reel outputs where appropriate: interactive diagrams, explainers, study cards, infographics, slide presentations, narrated walkthroughs, code demos and research briefs.
- Preserve provenance and distinguish source excerpts, paraphrases, generated explanations and user-authored edits.
- Include preview, revision history, export, draft management and explicit publish controls. Never publish to a social account without explicit user confirmation and authorized provider workflow.
- Use domain-specific templates; DSA visualization, cloud update and internship explainer need different instructional structures.

### A15.7. Editorial integrity, safety and rights
- Do not copy full articles, paid course material, creator videos, codebases or proprietary media into derivative reels. Summarize in original wording, use only lawful brief attributed excerpts and link sources.
- Respect open-source licenses and attribution for code, screenshots, diagrams, music, fonts, datasets and media; maintain rights/provenance manifest.
- Never fabricate launches, quotes, contributor achievements, jobs, benchmarks, incident causes or product capabilities. Verify opportunities against official sources and expiry dates.
- Keep security content defensive and authorized. Do not turn short reels into unsafe operational instructions.
- Provide report/correction, withdrawal, source recheck and expiry for time-sensitive opportunities/superseded releases.
- Label AI-generated/assisted content appropriately; never misrepresent an avatar as a real human or generated demo as real company footage.

### A15.8. Quality metrics and acceptance criteria
Measure educational quality rather than raw watch time: source validity, factual correction rate, technical review pass rate, learning objective completion, recall/transfer, lesson click-through, practice completion, learner feedback, accessibility and production defects. Watch time is diagnostic, never the sole optimization target.

Acceptance requires:
- Fresh, deduplicated, source-attributed discovery across all subjects and A14 industry scope, including permitted social sources.
- Useful 30–120 second reels for concepts, patterns, hacks, updates, OSS, failure lessons and verified opportunities.
- Verified source manifest, technically reviewed script, storyboard, natural intelligible voice, synchronized captions, legible visuals and reliable playback.
- At least one talking companion presenter works end-to-end with consistent appearance, natural TTS, synchronized lip movement and accessible alternatives.
- Each reel opens the exact related lesson/challenge/repository/opportunity and preserves learner context.
- User can create, edit, preview, regenerate, export and explicitly publish original multimedia with provenance intact.
- Preferences, saves, progress, feedback and content lifecycle persist across sessions/devices.
- No fabricated facts/opportunities, rights violations, unauthorized social scraping, fake human identity claims or unreviewed auto-publishing.

