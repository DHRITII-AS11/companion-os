# Companion Academy — Learning Environment v1

## Product contract

Academy is a learner-centred environment, not a user-facing course authoring dashboard. It combines platform-curated curricula, learner-owned generated learning, source-grounded study material, practice, coaching and evidence-weighted progress.

## Feature coverage

| Capability | Implemented workflow | Evidence boundary |
|---|---|---|
| Learning Paths | Curated skill trees and generated paths from a learning goal, target outcome, level and optional Knowledge Library document. Generated nodes use the existing seven-stage graph and prerequisite unlock rules. | Model sequencing requires a configured provider; deterministic fallback is labelled. A generated path is a draft, not a credential. |
| Courses & Lessons | Platform-owned starter catalogue is materialized idempotently. Learners can generate personal courses, open ordered lessons, inspect objectives/examples/practice/hints, record reflections and track progress. | Lesson completion is self-reported learning activity, not proof of mastery. Shared starter content is read-only. |
| AI Tutor | Skill-context chat with mentor, hint, debug, architect, review and challenge modes; stage feedback uses the existing tutor endpoint. | Model answers require configured provider credentials. Fallback is not represented as live model reasoning. |
| Practice Studio | Source-derived written quizzes, server-timed mock tests, Engineering Arena coding challenges, practical projects and review workflows. | Knowledge quiz grading is advisory keyword coverage; coding execution is isolated-runtime gated; project approval is review gated. |
| Knowledge Library | Upload PDF, DOCX, TXT, Markdown and CSV; index chunks; search and ask source-grounded questions; derive paths, quizzes and course/roadmap content from selected material. | Extraction quality depends on parser availability; scanned-PDF OCR requires its optional runtime. Answers cite retrieved source chunks and must be checked against originals. |
| Learning Analytics | Track/skill competency signals, 30-day active-day and activity consistency, evidence provenance, recency-weighted learning estimates, weak areas, recommended next actions and retention refreshers. | Missing evidence is reported as insufficient. Self-reported activity is not promoted to verified mastery. |
| AI-generated Learning | Generate courses and roadmaps from goals or uploaded source material; lessons contain objectives, examples, scenarios, exercises, hints and seven-stage guides. | Structured model generation is credential-gated. Deterministic scaffolds are clearly labelled and should be reviewed before use. |

## Main user journey

1. Explore a curated learning path or create one from a concrete capability goal.
2. Optionally select a Knowledge Library source to ground the generated roadmap or course.
3. Open a lesson and study its explanation, examples, references and guided stages.
4. Ask the tutor for a concept explanation, hint, debugging help, design review or challenge.
5. Practise with a source quiz, timed mock test, coding challenge or project assignment.
6. Record reflections and practical evidence; submit project work for review.
7. Review analytics for weak areas, verified competency and the next recommended action.

## API entry points

- GET /api/v1/academy/paths and GET /api/v1/academy/paths/{path_id}
- POST /api/v1/academy/generation/learning-path
- GET /api/v1/academy/courses and GET /api/v1/academy/courses/{course_id}
- POST /api/v1/academy/courses/catalog/seed
- POST /api/v1/academy/courses/generate
- POST /api/v1/academy/knowledge and its search, ask, learning-path and quiz routes
- POST /api/v1/academy/knowledge/quizzes/{quiz_id}/start and /submit
- GET /api/v4/academy/intelligence
- POST /api/v1/academy/skills/{skill_id}/stages/{stage}/complete
- POST /api/v1/academy/skills/{skill_id}/submit and /review

## Release gates

- Run the complete backend test suite, frontend production build, browser accessibility/UX tests, PostgreSQL migration tests and sandbox isolation tests.
- Configure model credentials before expecting model-generated lessons, roadmaps or tutoring.
- Configure OCR dependencies for scanned PDFs.
- Validate the user experience in a real browser at desktop and mobile breakpoints.
- Merge in stack order; do not deploy this branch directly as a production release.


## Teaching strategy v1.1 — concept-adaptive instruction

Academy prioritizes teaching quality and learner understanding over certification workflows. Generated lessons select a teaching method appropriate to the subject rather than reusing a generic lesson template.

- Algorithms and data structures: small-input traces, state tables, invariants, boundary cases and complexity reasoning.
- Mathematics: intuitive quantities, stepwise derivations, symbol interpretation, assumptions and worked calculations.
- Operating systems, architecture and networks: component maps, event traces, state/resource transitions and failure analysis.
- Databases: relational examples, constraints, before/after table state, query reasoning and transaction boundaries.
- AI/ML: data and representation pipelines, small numerical/token examples, training-versus-inference and error analysis.
- Security: assets, trust boundaries, threat assumptions, control mapping and negative tests.
- Web engineering: end-to-end user-action traces across browser, API, validation, persistence and response.

Model-authored lessons should include a mental model, precise explanation, stepwise mechanism, worked example, misconceptions, usage conditions, trade-offs, transfer task, concept check and recap. The UI renders these as readable teaching sections rather than opaque JSON. The deterministic no-provider path supplies a domain-sensitive teaching plan and explicitly identifies itself as a scaffold; it does not claim to be a fully authored subject explanation.

Certification and credential workflows are not the current objective. The primary quality target is whether the learner can understand, explain, apply and transfer the concept.


## Expanded technical curriculum catalogue

The platform-owned starter catalogue now has dedicated tracks for:

- Computer and developer foundations; programming languages and runtime internals; computer science core and mathematics; data structures and algorithms.
- Frontend and web engineering; backend engineering and API development; advanced backend and distributed services; databases and storage systems; software testing and quality engineering.
- System design and architecture; networking and Internet protocols; cloud-native and platform engineering; automation and scripting.
- Machine learning; deep learning and neural networks; generative AI and LLM engineering; data engineering and analytics; AI agent engineering.
- Operating-system internals; Linux, Windows, macOS and BSD systems; Android OS and mobile platform engineering; embedded systems and hardware/software.
- Reverse engineering and program analysis, taught only with authorized binaries and lab samples.
- Cybersecurity, industrial engineering and startup practices, and career readiness.

These are independent course tracks with explicit module lists, not merely keywords inside a broad web-development course. The catalogue seeder is idempotent: newly added course titles and modules are materialized on the next startup or catalogue seed call without deleting learner-owned courses or existing progress.

The teaching profile layer includes dedicated approaches for backend/API contracts, system-design trade-offs, safe automation, OS internals, Android platform layers, reverse engineering evidence, and deep-learning tensor/gradient walkthroughs. Curated lessons now expose the same teaching fields as generated lessons. Their deterministic explanations remain structured teaching scaffolds and should be expanded with model-authored, source-verified content when an AI provider is configured.


## Structured curriculum and capability progression — 2026.12.1

The curated catalogue now attaches a versioned curriculum blueprint to each seeded course:

- Explicit prerequisite guidance and a target capability outcome.
- A chapter/lesson syllabus derived from the course's ordered modules.
- A domain-specific practical lab specification for each lesson, including objective, test cases, deliverable and assessment dimensions.
- A progressive three-stage project ladder with required implementation, test/experiment and documentation evidence.
- A dual-mode progression policy: structured prerequisite-aware learning and free exploration.
- A completion policy that separates activity records from verified capability. Opening or completing a lesson does not unlock mastery; independent assessment, transfer work or reviewed project evidence is required.

Existing platform-owned catalogue lessons are upgraded idempotently when the curriculum version adds missing practical fields. Learner-owned courses and progress are not rewritten. The frontend displays the syllabus, prerequisites, labs and project ladder.

The lab and project entries are specifications, not claims of execution or automatic verification. The current fallback lesson text remains a deterministic teaching scaffold; provider-backed, subject-specific authored explanations and reviewed project evidence remain separate quality gates.


## Practice sheets, assessments and human-centred lesson presentation

Academy now provides a deterministic lesson practice-sheet generator. Each lesson sheet contains four scenario-based MCQs with distractors, written transfer questions, and three practical homework/assignment briefs. Assignments are framed around startup constraints, growing-product engineering, improving an existing solution, operational trade-offs and measurable acceptance criteria.

Learners can submit MCQ choices, written answers and homework evidence through the lesson assessment form. MCQs are auto-scored by a transparent answer key. Written answers and homework are stored as pending review; they are not represented as automatically evaluated or as proof of mastery. Submissions are versioned against the lesson version and scoped to the submitting learner.

Lesson generation prompts now require a warm, conversational teaching voice, plain-language explanations, concise paragraphs, meaningful emoji signposts and visualisation cues. Emojis are used sparingly to improve navigation without weakening technical precision. Visual cues are prompts for an explanatory animation; actual GIF delivery requires a curated, accessible and licensed media source and is not yet enabled.

## Engine maturity and limitations

The curriculum engine is not a trained ML model. It is a deterministic Python rules-and-template engine that builds metadata in linear time relative to the number of modules. This is efficient for catalogue assembly, but keyword-based domain selection and reusable lab patterns are not sufficient for expert-quality authored teaching across every subject.

Configured AI-provider course generation remains a separate model-backed path with structural validation. It is not fine-tuned by this curriculum module. Without provider credentials, lesson text and practice sheets remain deterministic scaffolds. Model-authored output still needs source grounding, factual checks, rubric validation, evaluation datasets and human review before it should be treated as production-grade instruction.

The next maturity gates are: explicit course-domain metadata instead of title substring inference; replacing provisional sequence edges with expert-reviewed semantic prerequisite graphs; domain-specific question banks and calibrated difficulty; semantic question quality and factuality evaluation; rubric scoring with calibrated confidence; source-grounded industry cases with citation verification; and automated quality evaluation for ambiguity, accessibility and reading level.


## Evidence upload and instructor review update

Academy now has a multipart evidence intake and a reviewer workflow. Learners can submit text, documents, source code, images, audio and video formats from homework forms. Evidence is owner-scoped, size-limited, MIME-checked and stored with a checksum. Instructors are selected through the backend `ACADEMY_REVIEWER_IDS` allowlist and can inspect the original file, judge against the assignment and provide written feedback.

Current analysis boundaries are explicit: text/code and PDF/DOCX can be extracted; images can be analysed only when a compatible vision provider is configured. Audio evidence is transcribed and rubric-analysed when the configured provider supports the speech transcription endpoint; this assesses transcript content, not voice quality or non-speech audio. Video evidence can be sampled into up to six frames with FFmpeg and evaluated by a configured vision model; audio and unsampled moments are not assessed. The bounded inline database blob is not a long-term replacement for private object storage.

Practice sheets now have deterministic structural quality gates and assessment feedback includes an initial misconception-driven revision plan. These gates do not certify semantic correctness, and a wrong answer is not sufficient evidence of a stable misconception.


## Performance dashboard and visual teaching update

Academy now exposes a learner performance endpoint at `GET /api/v1/academy/performance`. It compares repeated MCQ attempts at lesson level, reports point deltas and course averages, and surfaces the coaching and weak-concept revision signals. First attempts are baselines. Scores are not equivalent to mastery, and cross-topic/difficulty comparisons are advisory.

Lessons also render a lightweight accessible SVG concept animation for common flows (process scheduling, neural data flow, API requests, graph traversal and OS boundaries). These are locally rendered teaching aids with alt descriptions and reduced-motion handling; they are not GIF files. A curated, licensed, concept-specific GIF library remains outstanding.
