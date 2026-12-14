# API Reference

Base: `/api/v1`

- `GET /health`, `GET /api/v1/status`, `GET /api/v1/implementation`
- `GET|POST /api/v1/resources/{resource_type}`
- `PATCH|DELETE /api/v1/resources/{resource_type}/{id}`
- `POST /api/v1/kernel/chat`
- `GET /api/v1/kernel/conversations` and `/api/v1/kernel/conversations/{id}`
- `GET|POST /api/v1/memory`, `PATCH|DELETE /api/v1/memory/{id}`, `GET /api/v1/memory/search?q=...`
- `GET /api/v1/agents`
- `POST|GET /api/v1/missions`, `POST /api/v1/missions/{id}/run` — local role handlers create structured planning artifacts; a completed run means local handlers finished, not that real-world work or external actions are complete. Each specialist has a read-only tool allowlist; tool results are persisted in mission artifacts.
- `POST /api/v1/academy/generate-lesson?course_title=...&lesson_title=...`
- `POST /api/v1/daily/generate`
- `GET /api/v1/analytics` — aggregate workspace counts plus longitudinal growth summary.
- `GET /api/v1/analytics/growth` — 14-day explicitly dated activity series, descriptive trend, active days and completion counts. Predictive projections are intentionally omitted until validated against adequate longitudinal learner evidence.
- `GET /api/v1/intelligence/technology?refresh=true` — fetch seven allowlisted official developer RSS/Atom feeds, parse bounded items, canonicalize URLs, remove tracking parameters, deduplicate cross-feed articles, rank by publication recency, label freshness and cache results for 30 minutes with stale-cache fallback. Items are not independently fact-verified.
- `POST /api/v1/engineering/run-python` — Docker-isolated Python challenge execution; see `docs/SANDBOX.md`. Docker absence returns 503 and there is no host fallback.
- `POST /api/v1/academy/tutor/feedback` — evidence checklist feedback for an unlocked skill; deterministic local feedback, not an LLM or correctness judge.

Supported resource types are declared in `backend/app/catalog.py`. Credential-like fields are rejected from generic JSON payloads. Protected routes resolve an active principal. In development/test, the reserved `local` principal can be used without a bearer token only when `API_TOKEN` is unset. In production, `API_TOKEN` is reserved for principal provisioning and token rotation; protected user routes require a signed principal access token created with `PRINCIPAL_TOKEN_SECRET`.

## Daily OS — privacy and data rights

- `GET /api/v1/daily-os/consent` and `PUT /api/v1/daily-os/consent` — inspect or update explicit behavioural-analytics consent and a 30–3,650 day retention preference.
- `GET /api/v1/daily-os/export` — export the authenticated learner's profile, goals, consent and up to 100 activity events from the latest 30 days when consent is enabled. Response metadata states the scope and exclusions; this is not a full account export.
- `DELETE /api/v1/daily-os/activity` — erase the authenticated learner's normalized/legacy activity and derived recommendations, schedules and assessment model; disable consent. User-authored profile and goals are retained.
- `GET|POST /api/v1/daily-os/activity` — read recent evidence or record a compact event; event writes require explicit consent.

## Academy — generated learning paths

- `POST /api/v1/academy/generation/learning-path` — generate a learner learning path from `goal`, `target_outcome`, `learner_level`, `node_count` and optional `source_document_id`. A configured model returns schema-validated skill nodes and prerequisite edges; if the provider is unavailable or output is invalid, Academy creates a clearly labelled deterministic scaffold. Generated nodes enter the same seven-stage skill progression and proof-of-skill review lifecycle as curated paths.
- `GET /api/v1/academy/paths` and `GET /api/v1/academy/paths/{path_id}` — browse generated and platform-curated learning paths.

## Academy — capability progression

- `GET /api/v1/academy/paths` — list seeded learning paths.
- `GET /api/v1/academy/paths/{path_id}` — skill tree and progression summary.
- `GET /api/v1/academy/skills/{skill_id}` — skill detail, seven-stage guide, evidence and submission.
- `POST /api/v1/academy/skills/{skill_id}/stages/{stage}/complete` — body: `{ "evidence": "..." }`; Pydantic validates evidence at 12–12,000 characters, stages must be completed in order, retries are idempotent, and locked skills reject progression.
- `POST /api/v1/academy/skills/{skill_id}/submit` — body: `{ "repository_url": "...", "summary": "...", "files": [] }`; requires all seven stages, a 30-character project summary and an HTTPS repository URL from GitHub, GitLab or Bitbucket when supplied. A pending or approved submission cannot be overwritten.
- `POST /api/v1/academy/skills/{skill_id}/review` — body: `{ "scores": { "requirements_met": 0, "correctness": 0, "code_quality": 0, "tests": 0, "documentation": 0 }, "notes": "..." }`; all five rubric dimensions are scored 0–5. Approval requires an average of at least 4 and no dimension below 3.
- `GET /api/v1/academy/journey.md` — export the current skill journey as Markdown for a GitHub repository.

Academy startup seeding is idempotent and repairs missing skill nodes without resetting existing progress. Linked Engineering Arena assessments use server-side hidden tests for mapped skills; open-ended Academy projects still require a separate human rubric review and are not automatically certified. The Engineering Lab and Engineering Arena use Docker-gated execution with resource restrictions and no host fallback. Adaptive skill intelligence uses verified assessment/project evidence and explicitly reports insufficient evidence rather than inferring mastery.

## Academy — courses, lessons and knowledge

- `POST /api/v1/academy/courses/catalog/seed` — idempotently materialize the platform-owned starter catalogue and its lesson records. Shared catalogue courses/lessons are immutable; learner progress is stored separately.
- `GET /api/v1/academy/courses`, `GET /api/v1/academy/courses/{course_id}` — browse course catalogue and inspect ordered chapters, lessons and learner progress. Generated and curated courses expose chapter groups; legacy lessons are grouped under `Course lessons`.
- `POST /api/v1/academy/courses/generate` — generate a learner-owned course from `goal`, `target_outcome`, `learner_level`, `lesson_count` and optional `source_document_id`. A configured model produces schema-validated lessons; without model credentials a deterministic scaffold is returned and labelled honestly. Every generated course also creates a learner-owned, prerequisite-locked skill path and ordered skill nodes in the Academy progression graph. Generated lessons include objectives, practical examples, engineering scenarios, solution approaches, progressive hints, exercises and a seven-stage guide.
- `POST /api/v1/academy/courses/{course_id}/lessons/{lesson_id}/complete` — records a learner reflection and confidence. This is learning-activity evidence only; it does not independently establish skill mastery.
- `POST /api/v1/academy/knowledge` — upload PDF, DOCX, TXT, Markdown or CSV study material. Search, grounded Q&A, document-derived skill paths, source-based practice quizzes and server-enforced timed mock tests are available under the Knowledge Library routes below. Timed tests use `POST /api/v1/academy/knowledge/quizzes/{quiz_id}/start` and the existing `/submit` route; the backend validates the deadline and records expired attempts.

## Credential-gated integrations

- `GET /api/v1/integrations/github/connect` — create a 10-minute, one-time HMAC-signed OAuth state and return the GitHub authorization URL. Configure `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI`, `GITHUB_SUCCESS_URL`, `OAUTH_STATE_SECRET` and `TOKEN_ENCRYPTION_KEY`.
- `GET /api/v1/integrations/github/callback?code=...&state=...` — public OAuth redirect endpoint protected by signed, persisted, expiring, one-time state; exchanges the code and stores the token encrypted with Fernet. The callback intentionally does not require the local bearer header because the provider redirect cannot attach it.
- `GET /api/v1/integrations/github/status` — reports connection metadata only; never returns the token.
- `POST /api/v1/integrations/github/publish-journey` — body: `{ "owner": "...", "repository": "...", "path": "COMPANION_LEARNING_JOURNEY.md", "confirm_publish": true }`. Requires explicit confirmation and the GitHub `repo` scope. Publishes/updates the generated learning journey file.
- `POST /api/v1/payments/razorpay/orders` — body: `{ "amount_inr": 499, "description": "..." }`; creates a Razorpay INR order and records its order ID.
- `POST /api/v1/payments/razorpay/verify` — body: `{ "order_id": "...", "payment_id": "...", "signature": "..." }`; verifies the HMAC signature and checks the payment against Razorpay's API. A payment is marked paid only when provider status is `captured`.

Razorpay requires `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET` for the complete payment lifecycle. Subscription, cancellation, refund and signed webhook reconciliation endpoints are documented below. Internal invoice/ledger records are management tools, not statutory tax invoices or accounting certification. Keep provider secrets in backend environment variables and rotate them if exposed.

### Mission inspection

- `GET /api/v1/missions/{mission_id}` returns the saved plan and each step's status, instruction and structured output artifact.
- Mission execution checkpoints every completed step. Re-running a blocked mission resumes from the first incomplete step rather than replaying successful handlers. A completed mission is idempotent and is not re-executed.

- `POST /api/v1/payments/razorpay/webhook` accepts Razorpay events only after validating `X-Razorpay-Signature` against the exact raw body with `RAZORPAY_WEBHOOK_SECRET`. `X-Razorpay-Event-Id` is persisted for idempotency. Captured/paid and failed events update the matching local order record. Configure the webhook URL and secret in the Razorpay dashboard; this endpoint does not use the local bearer token because provider signature verification is its authentication boundary.

### Optional model-assisted Academy tutor

`POST /api/v1/academy/tutor/feedback` uses the deterministic local evidence checklist when no model provider is configured. If `AI_API_KEY`, `AI_BASE_URL` and `AI_MODEL` are set, it calls the configured OpenAI-compatible chat-completions endpoint for constrained JSON coaching. Remote model endpoints must use HTTPS. Model output is validated and remains advisory; it never proves code correctness or execution.

### Optional model-assisted agent artifacts

When the model provider is configured, local specialist handlers request typed JSON artifacts for research, tutoring, problem-solving, engineering, debugging, career, creator and review tasks. The runtime validates the expected artifact type and output size. This does not change the agent tool allowlists: model-generated artifacts cannot invoke shell commands, publish content, send messages, or make payments. Mission execution remains sequential and checkpointed.

### Optional model-assisted kernel chat

`POST /api/v1/kernel/chat` uses deterministic local intent/reply logic by default. With `AI_API_KEY`, `AI_BASE_URL` and `AI_MODEL`, the same endpoint uses structured model output with up to ten recent conversation messages and relevant retrieved memories. The response includes `response_mode`; assistant-message metadata records the same mode. The model has no external-action tools in this chat path.

### Razorpay subscriptions

- `POST /api/v1/payments/razorpay/subscriptions` creates a subscription against a merchant-configured Razorpay plan (`plan_id`, bounded `total_count`, `quantity`, and `customer_notify`).
- `GET /api/v1/payments/razorpay/subscriptions` lists locally tracked subscription states.
- `POST /api/v1/payments/razorpay/subscriptions/{subscription_id}/cancel` requires `confirm_cancel=true`; `cancel_at_cycle_end` controls immediate versus cycle-end cancellation.
- The signed webhook inbox reconciles `subscription.activated`, `charged`, `pending`, `halted`, `cancelled`, `completed`, `paused` and `resumed` events using a database-enforced event ID. Configure `RAZORPAY_WEBHOOK_SECRET` to activate this lifecycle.

- `GET /api/v1/payments/razorpay/orders` lists locally tracked one-time orders with captured, refunded and remaining amounts.
- `POST /api/v1/payments/razorpay/{order_id}/refunds` requires `confirm_refund=true` and a client-generated `idempotency_key`; `amount_inr` is optional (omitted means reserve the remaining captured balance). A durable owner-scoped reservation is committed before the provider call, preventing concurrent requests from exceeding the captured amount. Reuse the same key for retries. Ambiguous provider responses retain the reservation until a signed webhook/manual reconciliation. Refund balances and ledger entries are reconciled idempotently against provider refund ID, payment ID and amount.

### Engineering challenge assessment

- `GET /api/v1/engineering/challenges` returns challenge descriptions, starter code and test counts; hidden test inputs and expected outputs are not included.
- `POST /api/v1/engineering/challenges/{challenge_id}/assess` accepts bounded Python source files and runs server-side cases in separate Docker containers. The response contains score, pass count and per-case output feedback. This score is scoped to the challenge suite and is not a full security or code-quality certification.

Technology intelligence currently checks seven allowlisted official developer feeds: GitHub Blog, Python Insider, Mozilla Hacks, Microsoft DevBlogs, Docker Blog, NVIDIA Developer Blog and Google Developers Blog. Feed failures are reported per source and cached results are retained when refreshes fail.

## Character Studio — CR-26

All routes below are protected by the local API-token boundary. See `docs/CR26_CHARACTER_STUDIO_IMPLEMENTATION.md` for runtime setup and exact limitations.

- `GET /api/v1/character-studio/capabilities` — report local runtime availability.
- `GET|POST /api/v1/character-studio/characters` — list/create persistent character profiles.
- `GET|PATCH /api/v1/character-studio/characters/{id}` — inspect/update a profile.
- `GET /api/v1/character-studio/characters/{id}/portrait.svg` — current SVG or generated PNG portrait.
- `POST /api/v1/character-studio/characters/{id}/references` — upload validated PNG/JPEG/WebP reference image.
- `POST /api/v1/character-studio/characters/{id}/generate` — use optional local Diffusers generation with a stable per-character seed and optional reference-image conditioning; deterministic SVG fallback remains available. Generation attempts are recorded in the identity profile.
- `POST /api/v1/character-studio/characters/{id}/sheets/expressions|poses`, `GET .../sheets/{kind}.svg` — generate persistent seven-expression or six-pose identity reference sheets.
- `GET /api/v1/character-studio/characters/{id}/versions`, `POST .../versions/restore/{index}` — profile history and restore.
- `POST /api/v1/character-studio/characters/{id}/export/glb`, `GET .../character.glb` — Blender 4.x profile-based GLB generation/download.
- `POST /api/v1/character-studio/scripts/parse` — parse scenes, speakers, backgrounds, emotions and gestures.
- `GET|POST /api/v1/character-studio/projects`, `GET /projects/{id}` — persistent video projects and storyboard.
- `GET /projects/{id}/timeline.json`, `PATCH /projects/{id}/timeline` — retrieve/edit timeline.
- `GET /projects/{id}/timeline/versions`, `POST /projects/{id}/timeline/restore/{index}` — saved timeline versions.
- `POST /projects/{id}/render` — synchronous MP4 render with bounded width/height/fps; defaults to 1920×1080 at 25 fps.
- `POST /projects/{id}/render/jobs`, `GET /projects/{id}/render/jobs`, `GET /render/jobs/{job_id}`, `POST /render/jobs/{job_id}/retry` — persisted background render jobs with queued/running/completed/failed states, error checkpointing, process-interruption detection and explicit retry.
- `GET /projects/{id}/render.mp4`, `/subtitles.srt`, `/audio.wav` — download rendered outputs.
- `POST /avatar/speak`, `GET /audio/{uuid}.wav`, `POST /tutor/respond` — local voice synthesis, audio retrieval and character tutor response.
- `POST /avatar/align` — multipart PCM WAV + exact transcript; invokes Montreal Forced Aligner and returns phone-derived timed viseme cues.
- `GET /alignment/{uuid}.TextGrid` — retrieve the source forced-alignment output.

The media renderer requires FFmpeg and CairoSVG; local TTS requires eSpeak NG or Piper. Diffusers weights, Blender, Piper voice files and optional phonemizer are user-installed. Generated TTS still uses phonemizer/grapheme estimates unless the audio is passed through the forced-alignment endpoint.

## Engineering Arena

- `GET /api/v1/engineering-arena/tracks`, `/topics`, `/problems`, `/problems/{id}` — track/topic/problem catalog; hidden tests remain private.
- `POST /api/v1/engineering-arena/run` — custom input execution for C, Python, JavaScript or SQL.
- `POST /api/v1/engineering-arena/submit` — server-side test suite, persisted attempt, functional score, one-time XP and achievement unlocks.
- `GET /api/v1/engineering-arena/attempts`, `/profile`, `/patterns`, `/visualization/{problem_id}`.
- `POST /api/v1/engineering-arena/mentor` — logic, example, hints, pseudocode, flowchart, complexity, debug, optimize, review and interview modes.
- `POST /api/v1/engineering-arena/pattern-discovery` — record a pattern choice and reasoning; one-time reward per problem.

C/Python/Node execute only through restricted Docker runners; SQL uses a read-only in-memory SQLite runner. Runtime images are declared in `docs/ENGINEERING_ARENA.md`.

## Mission Control, Project Forge, Proof of Skill and Career Intelligence

Under `/api/v4/academy`:
- `GET /mission-templates`, `GET|POST /missions`, `PATCH /missions/{id}` — template-backed missions with guarded status transitions and review gates.
- `GET|POST /projects`, `POST /projects/plan`, `PATCH /projects/{id}` — project workspace, intent-to-roadmap and milestone/deployment gates.
- `GET /evidence`, `/portfolio` — evidence aggregation and portfolio summary.
- `GET|POST /career/profile`, `POST /career/compare`, `GET /career/resume-evidence.md` — career profile, evidence-based gap analysis and Markdown export.
- `GET|POST /teams` — local team-role simulation; not multi-user collaboration.

### Academy-to-Engineering assessment gate

- `POST /api/v1/academy/skills/{skill_id}/assess` with `{ "problem_id": "..." }` verifies that the learner has an accepted Engineering Arena attempt for the exact challenge linked to that skill.
- The verification is only available after the first five Academy stages are complete. It records the accepted attempt and completes the Practice stage; a learner cannot manually bypass a linked automated assessment by submitting free-text Practice evidence.
- Project submission remains blocked until all seven stages and the linked automated assessment are complete. Project review remains a separate evidence/rubric gate.


### Engineering Arena timed modes

- `GET /api/v1/engineering-arena/daily-challenge` returns the UTC-date challenge, public examples and current completion streak.
- `POST /api/v1/engineering-arena/daily-challenge/submit` accepts a normal solution payload but only for the assigned daily problem; the streak advances only after the hidden-test runner accepts it.
- `POST /api/v1/engineering-arena/interviews` starts a persisted, time-boxed three-question mock interview for a track and difficulty.
- `GET /api/v1/engineering-arena/interviews` and `GET /api/v1/engineering-arena/interviews/{id}` retrieve session history and current timer/progress.
- `POST /api/v1/engineering-arena/interviews/{id}/submit` submits one assigned question, rejects duplicates/out-of-session questions and records the aggregate functional score when all questions are submitted.


Memory search uses a bounded BM25-style lexical ranking over memory content, category and tags, with a small importance boost. If `COMPANION_EMBEDDING_MODEL` points to an already-downloaded local SentenceTransformer model, results blend learned embedding similarity with lexical score; the runtime never downloads weights. Duplicate posts in the same category are merged instead of creating repeated records. The Settings page exposes memory review, search, edit and delete controls.

## Permission-scoped agent tools

- `GET /api/v1/agents/tools` — registry of local tools, read/write classification and allowed specialist keys.
- `POST /api/v1/agents/{agent_key}/tools/{tool_name}` — invoke a registered tool with `{ "arguments": { ... }, "confirm": true }`. Read tools include resource/memory search, growth analytics and Academy path listing. Bounded write tools create workspaces, tasks, measurable goals, timezone-aware reminders, editable Academy course outlines or unpublished Creator drafts. Direct write calls and plan execution require explicit confirmation; specialist allowlists are checked server-side and every successful invocation writes an `agent_tool_execution` audit resource. Arbitrary shell, filesystem, generic network, publishing, payment and deployment actions are not exposed.

## Workspaces and Creator Studio

- `GET|POST /api/v1/productivity/workspaces` — list/create persistent workspaces.
- `GET|POST /api/v1/productivity/workspaces/{workspace_id}/tasks` — list/create tasks scoped to an existing workspace.
- `PATCH /api/v1/productivity/workspaces/{workspace_id}/tasks/{task_id}` — update task fields and status (`todo`, `in_progress`, `blocked`, `done`); cross-workspace task access returns 404.
- `GET|POST /api/v1/productivity/creator/drafts` — list/create content drafts.
- `PATCH /api/v1/productivity/creator/drafts/{draft_id}` — edit draft and save a revision snapshot. Published/archived drafts are immutable.
- `POST /api/v1/productivity/creator/drafts/{draft_id}/transition` — guarded editorial transitions: Draft → Review → Ready → Published; Review → Draft; Ready → Review; non-archived states → Archived. Review requires content and Ready requires review notes. `Published` records the user's confirmed state; it does not itself upload to a social platform.

## Project Forge artifacts, sandbox and GitHub sync

- `GET|POST /api/v4/academy/projects/{id}/artifacts` — list metadata/create a project file. Files are stored in the project record with 100-file/2 MB bounds, safe relative paths and basic secret/private-key rejection.
- `GET|PATCH|DELETE /api/v4/academy/projects/{id}/artifacts/{artifact_id}` — retrieve/edit/remove one artifact.
- `POST /api/v4/academy/projects/{id}/run` — run up to 12 submitted source/test files in the existing isolated Docker sandbox for Python, C or JavaScript; host execution fallback is not used. Output and execution metadata are persisted.
- `POST /api/v4/academy/projects/{id}/publish` — requires `confirm_publish: true` and a connected GitHub OAuth token. Publishes a project manifest and up to 20 saved files; partial syncs are recorded if a later file commit fails.

Project Forge file storage is a local project artifact store, not a full Git working tree. The UI provides an editor, sandbox run and explicit GitHub publication workflow. GitHub publication commits each file separately; a durable multi-file Git tree transaction remains a future integration improvement.

Project sandbox execution supports safe relative paths so multi-file projects can preserve a basic `src/` directory structure. C submissions can include `.h` headers; Python and JavaScript source files remain extension-constrained. The container mounts the submitted tree read-only and has no network access.


### Engineering problem editorials

- `GET /api/v1/engineering-arena/problems/{problem_id}/editorial` reveals the curated editorial only after at least one attempt exists for that problem. The response contains approach notes, pseudocode, a flowchart, complexity targets, comparisons, visualization traces and common pitfalls; it intentionally does not expose a complete solution implementation.

## Academy Knowledge Library

- `GET|POST /api/v1/academy/knowledge` — list or upload PDF, DOCX, TXT, Markdown or CSV material. Uploads are capped at 10 MB; extracted text is capped at one million characters and stored in bounded overlapping chunks.
- `GET|DELETE /api/v1/academy/knowledge/{id}` — inspect or remove a document. Removing source material preserves any generated learning path and marks its source as missing rather than deleting learner progress.
- `GET /api/v1/academy/knowledge/search?q=...` — retrieve relevant chunks with document, page and chunk references.
- `POST /api/v1/academy/knowledge/ask` — answer a question from selected documents using local retrieval and optional configured-model grounded generation. Model citations are accepted only when they match retrieved source chunks; without a model the answer is extractive.
- `POST /api/v1/academy/knowledge/{id}/learning-path` — derive a prerequisite-ordered skill path from document headings or source excerpts.

PDF/DOCX support is optional and requires `pip install -r backend/requirements-knowledge.txt`. Scanned image pages can use the optional PyMuPDF/Pillow/pytesseract adapter plus the Tesseract system binary (`TESSERACT_CMD` and `TESSERACT_LANG` configure the binary/language). OCR is bounded to six image pages per upload, three seconds per page and three million rendered pixels per page; page-level extraction provenance is included in chunks and citations. If the OCR runtime is missing, the API returns an explicit 503 instead of silently indexing an empty document.

- `POST /api/v1/academy/knowledge/{id}/quiz` — generate source-derived open-response questions using the configured model when available, otherwise deterministic templates tied to source chunks.
- `GET /api/v1/academy/knowledge/quizzes`, `GET /quizzes/{id}`, `POST /quizzes/{id}/submit` — list, inspect and submit practice attempts. Answer keys are not returned to the learner. The fallback score is keyword-coverage advisory, not semantic grading or certification.

When `COMPANION_EMBEDDING_MODEL` points to a local SentenceTransformer model already on disk, the Knowledge Library uses hybrid retrieval (65% embedding similarity / 35% BM25 lexical score) and caches content-versioned chunk embeddings. The same optional package list in `backend/requirements-neural-retrieval.txt` enables both memory and document retrieval. Search materialization is capped at 5,000 chunks per request.


## Social OAuth and Creator publishing

- `GET /api/v1/integrations/{provider}/connect|status` and `GET /callback` support credential-gated Google, LinkedIn and Meta OAuth. State is HMAC-signed, one-time and expiry-checked; access/refresh tokens are encrypted at rest. Google scopes include YouTube upload authorization and Creator Studio uses the resumable video upload protocol.
- `POST /api/v1/productivity/creator/drafts/{id}/publish-linkedin` requires explicit confirmation, a Ready editorial state, a LinkedIn platform draft and a connected LinkedIn account. It publishes text-only posts through the LinkedIn Posts API and records the returned post identifier.
- LinkedIn API version is configurable with `LINKEDIN_API_VERSION`. External platform permissions, app review and credentials must be configured by the operator.


## Adaptive Skill Intelligence & Retention

- `GET /api/v4/academy/intelligence?refresh_after_days=30` — evidence-weighted capability profile, per-track summaries, confidence labels, weakness signals, recommended next actions and retention refreshers. `refresh_after_days` is bounded to 7–365.
- `POST /api/v4/academy/intelligence/skills/{skill_id}/refresh` with `{ "note": "optional context" }` — persist an idempotent retention-check request. Returns the linked Engineering Arena `problem_id` when available so the frontend can open the challenge.

Competency scoring is intentionally conservative: accepted hidden-test challenge results and approved practical-project reviews are independent evidence; lesson-stage completion is displayed separately and never treated as mastery. A skill with no independent evidence has a null competency score. Retention reminders are non-punitive and do not remove XP or completed progress.


## Approval-first specialist agent plans

- `POST /api/v1/agents/{agent_key}/plans/propose` — create a deterministic or optional-model proposal restricted to the specialist's registered read-only tools.
- `POST /api/v1/agents/plans` — create a user-reviewed plan of registered tools permitted for the selected specialist.
- `GET /api/v1/agents/plans`, `GET /plans/{id}` — retrieve persistent plans and per-step checkpoints.
- `POST /api/v1/agents/plans/{id}/execute` — execute only with `{ "confirm": true }`; steps run sequentially and each successful result is audited.
- `PATCH /api/v1/agents/plans/{id}/steps/{step_id}` — correct a failed step's arguments while preserving completed steps.
- `POST /api/v1/agents/plans/{id}/cancel` — cancel a proposed or blocked plan.

Plan execution is bounded to the selected specialist's tool allowlist. Completed checkpoints are idempotently skipped on retry. No arbitrary shell, unrestricted filesystem, generic network, payment or external publishing tool is exposed.


Creator Studio publishing endpoints:
- `POST /api/v1/productivity/creator/drafts/{id}/publish-linkedin` — Ready LinkedIn text draft, explicit confirmation.
- `POST /api/v1/productivity/creator/drafts/{id}/publish-youtube` — Ready YouTube draft, explicit confirmation, bounded MP4/MOV/WebM upload and resumable transfer.
- `POST /api/v1/productivity/creator/drafts/{id}/publish-instagram` — Ready Instagram draft, explicit confirmation and public HTTPS image URL for a linked professional account.

## Academy course and lesson repository

- `GET|POST /api/v1/academy/courses` — list or create courses.
- `GET|PATCH|DELETE /api/v1/academy/courses/{course_id}` — inspect, update or delete a course and its child lessons/progress.
- `POST /api/v1/academy/courses/{course_id}/lessons` — create a lesson with objectives, prerequisites, explanation, examples, practice questions, hints, references, difficulty and order.
- `GET|PATCH|DELETE /api/v1/academy/courses/{course_id}/lessons/{lesson_id}` — retrieve, version-update or delete a lesson. Course ownership and duplicate lesson order/title are validated.
- `POST /api/v1/academy/courses/{course_id}/lessons/reorder` with the complete `lesson_ids` permutation — atomically reorder lessons without transient duplicate order values.
- `POST /api/v1/academy/courses/{course_id}/lessons/{lesson_id}/complete` — record a learner reflection and confidence rating. This is explicitly self-reported progress, not a correctness certificate.
- `GET /api/v1/academy/courses/{course_id}/progress` — report completed/current-version lesson counts and remaining lessons.

Editing lesson content increments its version and marks any earlier completion as `needs_refresh`; deleting a lesson also deletes its progress record. Generic resource mutation is blocked for course/lesson/progress records so these invariants cannot be bypassed.


## Current identity, business, proactive and security routes

- `GET /api/v1/auth/me` — return the authenticated principal's non-secret identity.
- `DELETE /api/v1/integrations/{provider}/disconnect` — remove this principal's saved GitHub, Google, LinkedIn or Meta credential from Companion OS. This does not revoke the remote provider grant; revoke it in the provider account settings.
- `POST /api/v1/auth/principals` — provision a principal with the master `API_TOKEN`; returns a signed principal token.
- `POST /api/v1/auth/logout` — revoke all previously issued tokens for the current principal.
- `POST /api/v1/auth/tokens/rotate` — issue a fresh token for an existing principal using the master credential. In production the master credential is not accepted on normal user API routes.
- `GET|POST /api/v1/business/ledger`, `GET /api/v1/business/summary` — owner-scoped management ledger and currency-safe financial summaries.
- `GET|POST /api/v1/business/invoices`, `POST /api/v1/business/invoices/{invoice_id}/transition` — draft/issue/pay/void internal invoice lifecycle.
- `GET /api/v1/business/usage`, `PUT /api/v1/business/subscriptions/{subscription_id}/usage-limits` — usage reporting and subscription quota configuration.
- `GET /api/v1/analytics/personal?days=90` — consent-aware activity, goal, skill and focus analytics.
- `GET|POST /api/v1/proactive/notifications`, `POST /api/v1/proactive/notifications/{notification_id}/read|snooze`, `GET /api/v1/proactive/summary` — persistent in-app notifications and reminder controls.
- `GET /api/v1/security/audit`, `GET /api/v1/security/readiness`, `GET /ready` — owner-scoped mutation audit, operational readiness and liveness/readiness support.
- `GET /api/v1/implementation` — live 22-phase capability map. Statuses distinguish implemented, bounded, credential-gated, runtime-gated and experimental functionality.

The live API schema is also available from FastAPI's OpenAPI endpoint in a running local development instance. External provider delivery and target-machine runtime support remain credential- and environment-dependent.
