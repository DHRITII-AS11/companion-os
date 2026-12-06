# Companion Academy — Education Intelligence Architecture

**Status:** target architecture and first shared engine primitives. This document distinguishes implemented behaviour from integrations still required. A deterministic Python rules layer is not a trained educational model.

## 1. Design principle

Academy is a teaching system, not a course catalogue. Every learner-facing technical term must be either:
1. already in the learner's demonstrated vocabulary,
2. defined in plain language before use, or
3. explicitly marked as an advanced term with its prerequisite explanation.

The backend is the source of truth for curriculum, lesson generation contracts, question generation, submissions, assessment evidence, performance history and coaching. The browser renders these results; it must not invent scores or mastery.

## 2. Logical architecture

```text
                    Learner / Web & Mobile UI
                              |
                       Academy API Gateway
                              |
            Identity, ownership, consent, rate limits
                              |
                   Orchestration / Job Queue
                              |
   +--------------------------+---------------------------+
   |                          |                           |
Curriculum Intelligence  Teaching Intelligence     Knowledge Intelligence
   |                          |                           |
Concept graph + DAG       Vocabulary/prerequisites   Source ingestion
Prerequisite resolver     Explanation planner        Retrieval + citations
Progression planner       Analogy/example planner     Provenance checks
   |                          |                           |
   +--------------------------+---------------------------+
                              |
                 Practice & Assignment Intelligence
                              |
       Question bank / variants / rubric / project briefs
                              |
                    Assessment Intelligence
                              |
       Evidence adapters -> modality analyzers -> rubric evaluator
                              |
               Learner Skill & Evidence Model
                              |
             Adaptive Learning + Performance Coach
                              |
         Trends, remediation, praise/accountability feedback
                              |
                 Analytics & learner dashboard
```

## 3. Shared learner and skill model

Store evidence per learner and concept, not just course completion:
- concept ID, skill ID, prerequisite IDs and target proficiency;
- evidence type (MCQ, written response, code, diagram, image, audio, video, project);
- rubric dimension scores, confidence, reviewer/model provenance and timestamps;
- attempts, difficulty, hints used, time and delayed-retention checks;
- misconception tags and remediation outcomes.

A lesson viewed or marked complete is activity evidence only. A single MCQ score is narrow evidence. Mastery requires multiple independent evidence types and transfer to a changed problem.

## 4. Seven cooperating engines

### Curriculum Intelligence
Owns explicit domain IDs, concept IDs, prerequisite edges, course maps and progression. Graph edges mean prerequisite -> dependent. Validate unknown nodes, self-dependencies and cycles before publishing. Use topological ordering (O(V+E)) to produce a safe sequence.

### Teaching Intelligence
For each concept: learner goal -> vocabulary audit -> prerequisite check -> plain-language mental model -> technical definition -> mechanism -> worked example -> counterexample -> boundaries/trade-offs -> retrieval check -> recap. Each technical term has a learner-friendly definition, why it matters and prerequisites. Analogy limits must be stated; analogies never replace the formal definition.

### Practice Intelligence
Build questions from concept IDs and misconception IDs. Require one defensible key, plausible distractors, rationale for every option, difficulty calibration and duplicate/ambiguity checks. Mix retrieval, trace, diagnose, predict, design and transfer tasks. Do not generate near-identical MCQs to inflate question counts.

### Assignment Intelligence
Generate product briefs with user/problem context, constraints, expected deliverables, acceptance tests, operational metrics and rubric. Clearly label sourced company facts versus hypothetical industry scenarios. Accept text, image, video, audio, document, code and diagram evidence through private object storage and metadata manifests.

### Assessment Intelligence
Route each evidence type to an appropriate analyzer. Text: rubric + semantic criteria. Code: static checks, tests and sandboxed execution. Diagram: structural rubric and image understanding. Image/video/audio: model-backed perception plus human review when confidence is low. Every judgement stores rubric evidence, confidence, limitations and reviewer provenance. Never claim a modality is supported until its analyzer is connected and tested.

### Adaptive Learning Intelligence
Aggregate evidence by concept, detect repeated misconceptions, recommend prerequisite remediation, adjust difficulty and schedule spaced retrieval. Use conservative confidence updates; a single quiz must not create a mastery claim.

### Knowledge Intelligence
Ingest trusted documentation and course sources, retrieve relevant passages, cite exact provenance and flag unsupported claims. Industry case studies must distinguish public source facts from constructed scenarios.

## 5. Performance and coaching

For comparable assessments, show current score, prior score, absolute point delta and direction. First attempt is a baseline, not a decline. Separate score trend from mastery confidence and from lesson-completion progress. Coaching should celebrate evidence-backed improvement, name declines without shame, and give a concrete recovery task. The coach must never fabricate progress or use insults.

## 6. Evidence pipeline and security

1. Upload through authenticated API with strict size, extension/MIME checks and selected magic-byte validation.
2. Persist a bounded evidence blob and SHA-256 manifest in the owner-scoped resource database.
3. Dispatch text, document, image, audio or video evidence to the available modality adapter.
4. Preserve analyzer limitations and confidence; never infer unseen work.
5. Route every assignment to the instructor review queue; reviewers are controlled by an explicit principal allowlist.
6. Persist rubric judgement, feedback and audit metadata; expose only learner-safe results.

Current limitation: small files (12 MB max) are stored inline in the database. This is not a production object-storage architecture; production needs private object storage, malware scanning, lifecycle retention and streaming.

Images use a configured vision-capable provider. Audio uses a configured transcription endpoint and evaluates transcript content only. Video uses FFmpeg to sample up to six frames for vision analysis; it does not assess the audio track or unsampled moments. Code is reviewed as text unless separately executed in an isolated sandbox.

## 7. API/service boundaries

- `curriculum_service`: graph validation, prerequisite readiness, course sequencing.
- `teaching_service`: vocabulary audit, lesson contract, concept explanations.
- `practice_service`: question bank, variants and quality gates.
- `assignment_service`: project briefs, rubric and evidence manifest.
- `assessment_service`: modality adapters, scoring and review queues.
- `learner_model_service`: skill evidence and confidence.
- `analytics_service`: time-series comparisons and weak-area trends.
- `coach_service`: evidence-grounded motivation and remediation.
- `knowledge_service`: retrieval, provenance and source quality.

## 8. Delivery gates

A capability is complete only when API, persistence, UI, security and tests are present. The first PR implementation already has course scaffolds, provider-validated lesson generation, deterministic practice sheets, MCQ scoring and text submissions. It does **not** yet have the full graph-backed curriculum, universal media analyzers, secure project-file workflow, full reviewer console, or validated skill mastery. Those remain explicit work, not claims.


## 9. Newly implemented evidence and assessment services

### Evidence intake
`POST /api/v1/academy/evidence/submit` accepts multipart homework evidence tied to a real course, lesson and homework task. Current allowlist: TXT, Markdown, PDF, DOCX, common source-code files, PNG/JPEG/WebP, MP3/WAV/M4A and MP4/WebM. It enforces a 12 MB cap, extension/MIME matching, basic file-signature checks for selected binary formats, authenticated ownership, SHA-256 integrity metadata and private owner-scoped persistence. Raw file bytes are never included in learner API responses.

Small files are stored inline as base64 in the Resource JSON payload. This is a bounded first implementation, not a scalable media object store. Production-scale video/media requires private object storage, lifecycle retention, malware scanning and upload streaming.

### Modality analysis
- Text/code: UTF-8 extraction and configured structured model rubric analysis.
- PDF/DOCX: document text extraction followed by rubric analysis.
- Images: configured vision-capable OpenAI-compatible model analysis.
- Audio: accepted and transcribed through the configured OpenAI-compatible speech transcription endpoint; rubric analysis evaluates transcript content only.
- Video: accepted, sampled into up to six frames with FFmpeg and analysed with a configured vision model; audio and unsampled moments are not assessed.
- If a provider is absent, the system returns an explicit awaiting-model status rather than inventing a judgement.

### Instructor review
Reviewer endpoints are protected by the explicit `ACADEMY_REVIEWER_IDS` backend allowlist:
- `GET /api/v1/academy/evidence/review-queue`
- `GET /api/v1/academy/evidence/{id}/file`
- `POST /api/v1/academy/evidence/{id}/review`

The reviewer can inspect the original evidence, set a judgement, add rubric dimension scores and provide actionable feedback. Reviewer access is denied when no allowlist is configured. The frontend exposes a review queue; operators must provision the allowlist in backend environment variables.

### Question-quality and adaptive feedback
Practice sheets pass deterministic structural gates: unique question IDs, exactly four unique options, exactly one key, non-duplicate option text and explanation presence. This checks structure, not semantic truth or distractor quality. Assessment responses now include wrong-answer concept/misconception tags and a targeted revision plan. This is an initial rule-based remediation signal, not a calibrated learner model.


## 10. Performance dashboard and animated teaching aids

`GET /api/v1/academy/performance` returns per-lesson attempt counts, current and previous MCQ percentages, point deltas, course-level averages, weak-concept signals and recent coach feedback. Comparisons are advisory and explicitly warn that topic/difficulty differences limit direct comparability. A first attempt is a baseline, not a decline.

The lesson UI now includes a lightweight local SVG concept-flow library with accessible descriptions and reduced-motion handling. It animates generic flows for scheduling, neural computation, API request paths, graph traversal and OS boundaries. It is not a curated GIF catalogue; bespoke concept-specific animations and licensed media curation remain future work.


## 11. Curriculum rules and vocabulary support

The prerequisite graph now uses a small curated rule set for common dependencies (for example HTTP before REST API design, REST/API foundations before authentication, forward propagation/gradients before backpropagation, and networking/system design before distributed systems). Rules are labelled `inferred`, not expert-certified. If no curated relation can be resolved for a course, the engine retains provisional sequence edges. Duplicate concept titles receive stable unique IDs. Kahn topological validation still rejects cycles and unknown endpoints.

The teaching strategy layer now supplies curated glossary cards for backend/API engineering, algorithms, operating systems, databases, security, deep learning, reverse engineering, automation, programming, system design, general machine learning, mathematics and web engineering. Model-authored lessons retain their generated definitions and are enriched with relevant curated terms when missing. These glossaries cover common domain vocabulary, not every possible technical term; a full terminology ontology and automated jargon-coverage audit remain outstanding.


## 12. Multi-evidence skill progression

The performance API now combines assessment submissions and reviewed homework evidence by course and lesson. It distinguishes MCQ-only evidence from written responses, text homework and file modalities. A lesson can be labelled `demonstrated_with_reviewed_evidence` only when at least two evidence types exist (including a non-MCQ artifact) and an instructor judgement is `meets`. Partial or unreviewed artefacts remain partial evidence. This is an evidence-strength rule, not a calibrated mastery probability or certification; the API explicitly returns `mastery_claim: false`.

The model is intentionally conservative. It does not yet use delayed retention, cross-context transfer scoring, code execution/test telemetry, reviewer calibration or psychometric item-response models. Those are required before stronger mastery claims are defensible.


## 13. Latest implementation hardening

- Course blueprints now include explicit external entry-requirement nodes in the concept graph, stable concept IDs, dependency provenance, and a validated topological order. The graph rejects unknown endpoints, self-edges and cycles. Domain prerequisites and inferred concept edges remain reviewable metadata; they are not treated as a learner lockout until demonstrated evidence is available.
- The lesson vocabulary cards now include plain-language explanations for prerequisite terms such as client/server, identity/credential, base case, derivative/chain rule, plaintext/ciphertext and kernel/process. A vocabulary audit flags known missing terms and unresolved acronym patterns. This remains a curated glossary, not a universal natural-language understanding guarantee.
- Practice questions now include a rationale for every answer option. The API withholds the answer key, global explanation and per-option rationales until the learner submits. The quality gate checks option-rationale coverage as well as unique IDs/options and explanation presence. These structural gates still cannot prove that a model-free distractor is semantically unambiguous in every lesson context.
- Instructor review now accepts both uploaded evidence and text-based lesson assessment submissions. Review records include reviewer identity, judgement, dimension scores, actionable feedback and timestamp. Only principals explicitly listed in `ACADEMY_REVIEWER_IDS` can access the queue or review endpoint.
- File evidence formats include GIF, common audio formats (MP3/WAV/M4A/OGG/AAC/FLAC), common video formats (MP4/WebM/MOV/MKV), presentations (PPTX), spreadsheets (XLSX), Jupyter notebooks, CSV, HTML and RTF, in addition to text, code, PDF, DOCX and still images. Audio is transcript-only; video analysis samples up to six frames and attempts bounded audio extraction/transcription for up to three minutes when an audio track and speech provider are available. Unsupported codecs, oversized files, unavailable provider models or missing FFmpeg result in an explicit unavailable/awaiting state, not a fabricated judgement.
- Performance comparisons now compare an attempt only with a previous attempt for the same lesson. The first attempt remains a baseline; cross-topic score comparisons are not presented as an improvement or decline.

Still not complete: private object storage, malware scanning, upload streaming, sandboxed code execution, audio-track analysis for video, full animation/media catalogue, universal jargon ontology, psychometric item calibration, reviewer calibration and validated mastery prediction. These are deployment-grade or research-grade extensions and must not be described as implemented.


## 14. Learner-specific prerequisite readiness

`GET /api/v1/academy/courses/{course_id}/curriculum/readiness` evaluates the course DAG against the signed-in learner's evidence. A course concept is marked demonstrated only when the learner has both an MCQ result of at least 80% and an instructor-reviewed non-MCQ artifact judged `meets`. The endpoint reports missing internal prerequisites and unassessed external entry requirements separately. It never blocks free exploration and explicitly states that this progression rule is not a mastery certification.


## 15. Domain-specific practice and full performance deltas

The deterministic question bank now selects incident scenarios and corrective actions by teaching domain (backend/API, algorithms, databases, system design, deep learning, operating systems, security, networking, automation, reverse engineering, web and programming). Each MCQ carries a concept ID, misconception ID and rationale for every option. Quality gates also check question length, difficulty labels, concept/misconception tags, answer-position concentration and duplicate prompts. This is still a rules-based question bank; it is not psychometrically calibrated and semantic correctness still requires expert review.

The performance API reports per-lesson MCQ deltas and reviewed-artifact rubric deltas separately. Reviewed-work comparisons are made only when consecutive reviews use the same rubric dimension set. Reviewers can assign a 0–4 overall rubric score in the UI; that score is normalized for trend display. Different assignment rubrics are not compared as if they were identical.


Goal-generated courses now receive the same curriculum blueprint, external entry requirements, stable concept IDs, validated DAG, domain labs and project ladder as platform-curated courses. The learner-specific readiness endpoint therefore applies to both generated and curated courses.
