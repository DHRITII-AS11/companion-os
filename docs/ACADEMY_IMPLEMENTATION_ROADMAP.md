# Academy Implementation Roadmap and Requirements Traceability

This document maps the recovered `Pasted text(20261205-082914).txt` requirements to the implementation in this repository. The product is a single-user, local-first engineering growth environment. It is not represented as a multi-user SaaS platform.

## Status definitions

- **Implemented-local** — working workflow, persistence, validation and tests exist in this repository.
- **Bounded** — working functionality exists with a deliberately documented safety or evidence boundary.
- **Credential/runtime-gated** — code is implemented, but requires user-supplied credentials, installed runtimes, model weights or external accounts.
- **Future/deferred** — requires a separate infrastructure or product decision and is not claimed as implemented.

## Product objectives

| Objective | Implementation | Status |
|---|---|---|
| Learn CSE fundamentals and industry technologies | Academy paths, seven-stage concepts, document knowledge library and quizzes | Implemented-local / model-assisted optional |
| Engineer production-oriented software | Ten Engineering Arena tracks, specialized labs, Project Forge, testing and incident mode | Implemented-local / Docker-gated |
| Practise algorithms and engineering judgement | DSA topic hierarchy, 60+ authored scenarios, hidden tests, pattern reasoning, daily challenge and timed interviews | Implemented-local / Docker-gated |
| Build portfolio projects | Project Forge artifacts, execution, milestones, GitHub publishing and Proof of Skill | Implemented-local / GitHub credential-gated |
| Earn and prepare for work | Career profile, evidence-vs-role comparison, creator drafts and resume-evidence export | Implemented-local; external job feeds/platform publishing not certified |
| Grow professionally | Goals, habits, activity analytics, mission workflows and team-role simulation | Implemented-local |

## Academy architecture and game progression

| Requirement from recovered specification | Implementation | Status |
|---|---|---|
| Skill Universe and hierarchical skill paths | 11 curated persistent paths plus goal- and Knowledge-Library-grounded generated paths, all using the same seven-stage capability and prerequisite graph | Implemented-local; generated model sequencing is credential-gated |
| Seven stages per concept | Understand, Visualize, Explore, Investigate, Solve, Practice, Demonstrate | Implemented-local |
| Prerequisite and unlock graph | Ordered stage gates, prerequisite-based skill unlocking and seed repair without progress reset | Implemented-local |
| XP, achievements and fair rewards | One-time rewards for accepted challenges and pattern discovery; achievements tied to demonstrated activity | Implemented-local |
| AI Tutor / Mentor | Context-aware tutoring from the selected skill, learning objective and current stage; persistent follow-up chat; mentor, hint, debug, architect, code-review and challenge modes; RAG context from the Knowledge Library | Bounded / model credential-gated; deterministic local fallback does not claim LLM reasoning |
| Assessment and mastery | Hidden-test challenge grading, track-specific rubrics, Academy-to-Arena assessment bridge and human practical-project review | Bounded; open-ended review is human-gated |
| Adaptive learner profile | Evidence-weighted skill/track scores, confidence, weakness signals and recommended actions | Implemented-local |
| Skill Decay Awareness | Time-since-verified-use refreshers; idempotent refresh request; no XP or progress loss | Implemented-local |
| Free exploration and replay | Challenge catalog, editorial after first attempt, daily challenge and repeat practice | Implemented-local |
| Course and lesson repository | Platform-owned starter catalogue with idempotently materialized lessons; goal-driven generated courses with relevant source-document retrieval; explicit chapter groups, ordered lessons, objectives, examples, engineering scenarios, solution approaches, seven-stage guides, exercises, references and reflection-based progress; each generated course also creates a prerequisite-locked skill path in the shared progression engine | Implemented-local; model generation is credential-gated; completion is explicitly self-reported |
| AI-generated learning paths and roadmaps | Generate a progressive skill graph from a goal, target outcome, level and optional Knowledge Library source; schema-validated prerequisites feed the existing capability progression and evidence lifecycle | Implemented-local; model sequencing is credential-gated; fallback is clearly labelled |
| Knowledge Library | PDF/DOCX/TXT/Markdown/CSV ingestion, chunk retrieval, grounded QA, source-derived skill paths and quizzes, and course/roadmap generation grounded in uploaded material | Implemented-local; optional parsers/model gated |
| Practice Studio | Source-based written quizzes, server-enforced timed mock tests, hidden-test coding challenges, a dedicated Practice Hub, Mission Control assignments, and Project Forge capstones | Implemented-local; timed-test scoring is advisory, mission review is human-entered, and code execution is Docker-gated |

## Engineering and project delivery

| Requirement | Implementation | Status |
|---|---|---|
| Ten engineering disciplines | DSA, Frontend, Backend, Database, API, ML, LLM, RAG, Agents, System Design | Implemented-local |
| Industry-based problems | Curated problem bank with constraints, examples, hidden tests, prerequisites, patterns and rubrics | Implemented-local |
| Multi-language execution | C, Python, JavaScript in Docker; SQL in restricted in-memory SQLite | Runtime-gated; no host fallback |
| Problem-specific workspaces | Monaco editors, frontend preview, API console, SQL, ML, RAG, agent permissions and system-design canvas | Implemented-local / browser runtime validation pending |
| Evaluation framework | Hidden tests, functional scoring, weighted track rubrics, architecture structure checks and optional model advisory | Bounded; model feedback is advisory |
| Voice-synchronized mentor | Browser speech recognition/synthesis, audio-boundary viseme approximation and synchronized code/visual cues | Browser/runtime-gated; phoneme-perfect live alignment is not claimed |
| Reverse learning | Debugging challenge, reverse-engineering mission template and evidence-driven incident scenarios | Implemented-local |
| Real-world scenarios | Incident Mode for API latency, memory leaks, migrations, RAG, agent loops and authorization regressions | Implemented-local |
| Mission Control | Templates, task progression, deliverables, submission and review gates | Implemented-local |
| Project Forge | Intent-to-plan, artifact editor/storage, safe path checks, Docker run, milestone lifecycle and GitHub sync | Implemented-local / Docker and GitHub credential-gated |
| Proof of Skill | Evidence aggregation, provenance distinction and Markdown career export | Implemented-local |
| Career readiness | Role skill comparison distinguishes verified from self-reported evidence | Implemented-local |
| Collaboration missions | Role/task simulation with explicit local single-user boundary | Bounded; real-time multiplayer deferred |

## External and target-machine requirements

These are intentionally supplied by the user and are not silently represented as complete runtime verification:

- Install frontend dependencies, then run `npm run build` and browser end-to-end tests.
- Install Docker and pull the documented C, Python and Node images before executing learner code.
- Install Blender 4.x and inspect generated `.blend` and `.glb` assets; refine artistic details if desired.
- Install FFmpeg, eSpeak NG or Piper, optional phonemizer, and Montreal Forced Aligner assets for the corresponding media workflows.
- Configure model provider credentials and/or local model weights for model-assisted tutoring, agent artifacts and optional learned retrieval.
- Configure GitHub OAuth, Razorpay credentials and provider-side plans/webhooks for those integrations.
- Run database migrations, backup/restore tests, production HTTPS configuration and independent security/accessibility reviews before deployment.

## Acceptance policy

A feature is not called complete merely because a route or screen exists. The repository must include a persisted workflow, validation, bounded failure behaviour, tests and documentation. Where an external runtime or account is required, code-level implementation and target-machine verification are reported separately. Scores are learning signals, not professional certification.

## Sakura Glass experience layer — implemented UI tranche

- Official visual direction: Sakura Glass — Quiet Intelligence. Japanese-inspired atmosphere is restrained to ambient surfaces; technical content and code readability take priority.
- Themes: Sakura Night and Sakura Day. Local controls: glass transparency and ambient lighting. Preferences persist in localStorage.
- Academy command centre provides entry points into the existing learning, visualisation, practice, engineering and proof workflows.
- The seven-stage learning progression is surfaced as a shared journey indicator. Existing API-backed progression remains authoritative.
- Remaining work includes browser validation, responsive QA on real devices, deeper dedicated Visual Lab and Revision Center experiences, full subject-specific simulation coverage, and end-to-end evidence/mentor synchronization. Do not mark those deferred items complete until implemented and tested.


## Teaching quality priority — current direction

The current Academy iteration prioritizes concept understanding and effective teaching over certification or credential workflows. Teaching strategy is selected by concept family: trace-based instruction for algorithms, derivation for mathematics, event/state walkthroughs for systems, data modelling for databases, pipeline reasoning for AI/ML, trust-boundary reasoning for security, and end-to-end request tracing for web engineering. Model-generated lessons include mental models, precise explanations, stepwise reasoning, worked examples, misconception contrasts, usage boundaries, trade-offs, transfer tasks, concept checks and recaps. The deterministic fallback remains clearly labelled as a teaching scaffold rather than a fully authored subject explanation.
