# Companion Academy — Engineering Arena

## Included tracks

The shared problem engine currently exposes ten tracks:

1. DSA & Algorithms
2. Frontend Engineering
3. Backend Engineering
4. Database Engineering
5. API Engineering
6. AI & Machine Learning
7. LLM Engineering
8. RAG & Knowledge Systems
9. AI Agent Engineering
10. System Design & Infrastructure

The DSA topic hierarchy includes arrays, linked lists, stacks, queues, trees, graphs, dynamic programming and reusable patterns. Initial challenge coverage includes Two Sum, Kadane, sliding-window maximum, prefix sums, lower bound, pointer reversal, bracket validation, printer queue, tree level-order, graph BFS, Dijkstra, climbing stairs, next-greater element, pattern recognition and debugging.

## Problem workflow

- Each challenge carries an industry application, statement, constraints, prerequisites, patterns, examples, language starter code and hidden tests.
- The problem listing/detail API never returns hidden test inputs or expected outputs.
- C and Python are enabled for DSA. JavaScript/Python are enabled for selected engineering challenges. SQL is enabled for the database query challenge.
- Run supports custom stdin. Submit runs the server-side test suite, records attempt history, returns the functional test score and awards XP once per problem.
- Achievements are derived from accepted submissions and distinct pattern discovery. Repeated accepted submissions do not farm XP.
- Mentor modes include logic, example walkthrough, progressive hints, pseudocode, flowchart, complexity, debug, optimize, code review and interview follow-up.
- Optional configured model review is advisory. It does not replace execution tests or certify complexity claims.
- Algorithm visualizer returns curated example traces and Mermaid flowcharts. It does not instrument arbitrary learner code at runtime.

## Workspace adapters

- DSA: code workspace, custom stdin, test output, topic prerequisites, pattern discovery, comparison of approaches, algorithm traces and voice-capable mentor.
- Frontend: isolated HTML/CSS/JS preview plus Node/Python challenge execution.
- Backend/API: browser-based HTTP request console for a user-supplied endpoint.
- Database: schema inspector and read-only in-memory SQLite query challenge.
- ML: CSV preview and precision/recall/F1 calculator.
- LLM: approximate context-window budget planner.
- RAG: Recall@K and MRR calculator.
- Agent: default-deny tool permission simulator.
- System design: JSON architecture workspace with a structural completeness check.

## API

All endpoints use `/api/v1/engineering-arena`:

- `GET /tracks`, `/topics`, `/problems`, `/problems/{id}`
- `POST /run`, `/submit`
- `GET /attempts`, `/profile`, `/patterns`, `/visualization/{problem_id}`
- `POST /mentor`, `/pattern-discovery`

## Secure execution

C runs in `gcc:13.5.0-bookworm`, Python in `python:3.12-alpine`, JavaScript in `node:22-alpine`. All Docker runners use no network, read-only source/root mounts, non-root UID, dropped Linux capabilities, no-new-privileges, process/memory/CPU limits, bounded output and short timeouts. The C container uses a restricted writable `/tmp` tmpfs for compiler output. No host execution fallback exists.

SQL uses an in-memory SQLite database, read-only authorizer, function allowlist, VM progress budget, row cap and no extension loading. It is not executed as arbitrary shell or filesystem SQL.

Pull the Docker images once before using the corresponding language:

```bash
docker pull python:3.12-alpine
docker pull gcc:13.5.0-bookworm
docker pull node:22-alpine
```

## Evaluation boundaries

- Automated scores measure the challenge test suite (or structural architecture fields), not professional competence.
- Execution time is wall-clock time including compilation for C. Memory is constrained by a container limit; actual peak memory is not measured.
- SQL challenge data is synthetic and in-memory.
- Browser API requests are made to the endpoint entered by the user and are subject to CORS/network policy.
- Frontend preview runs in a sandboxed iframe with no same-origin access and a restrictive CSP; it is a local practice preview, not a production browser farm.
- CSV preview and metric calculators are local educational adapters, not a full notebook runtime or ML training environment.
- RAG metrics, LLM budget and agent permissions are deterministic educational simulators; they do not call a vector database, model tokenizer or external tool executor.
- System-design score measures structural completeness only. Trade-off quality and architecture correctness require expert review or a configured model review.
- Browser speech recognition and synthesis availability/language quality depend on the user's browser and installed voices. The 3D Companion can receive voice events for synchronized approximate viseme animation.

## Verification

Backend tests validate catalog privacy, C/Python/Node Docker command isolation contracts, SQL read-only enforcement, topic hierarchy, progressive hints, pattern XP anti-farming, submission persistence and scoring. Actual container execution requires the user to pull images and have a working Docker daemon.

## Academy integration

Selected Academy capabilities link directly to an Engineering Arena challenge. The Practice stage is gated until the linked challenge has an accepted server-side attempt. The learner returns to Academy and verifies the accepted attempt; Academy records the attempt ID and functional/evaluation score as evidence. Free-text stage evidence cannot bypass a linked challenge. Project submission and human rubric review remain separate gates.

## Current DSA and evaluation coverage

- 64 curated engineering challenges are registered across ten tracks; 33 are DSA challenges and each non-DSA track has at least three applied industry scenarios.
- The DSA progression taxonomy contains 20 topic groups, including arrays, strings, linked lists, stacks, queues, searching, sorting, recursion/backtracking, trees/BST, BFS/DFS, shortest paths/MST, hashing, heaps, expression parsing, dynamic programming, greedy algorithms, tries, DSU, bit manipulation and Huffman compression.
- Public problem responses expose only visible examples. Hidden tests remain server-side.
- DSA submissions use a 100-point rubric: correctness (35), hidden-test coverage (20), time complexity (15), space complexity (10), approach selection (10), code quality (5) and explanation (5). Other engineering tracks use functional correctness (25), problem-solving approach (15), performance (15), architecture/design (15), code quality (10), testing/reliability (10) and explanation (10). Correctness/coverage are execution-derived; complexity, approach, architecture and readability use static heuristics unless an optional model advisory is configured. These scores are guidance, not formal complexity proofs.
- Pattern discovery evaluates both selected pattern and written reasoning. Daily challenge completion advances a UTC-day streak only after accepted hidden tests. Mock interviews persist three timed questions and enforce a closed-book UI/API policy for mentor and pattern endpoints.
- Mentor responses can include character speech cues tied to code line numbers and algorithm visualization steps; the Three.js companion emits cue events during browser speech or audio-timeline playback.

## Engineering Incident Mode

The incident library includes synthetic scenarios for API latency regression, worker memory growth, database migration failure, RAG retrieval degradation, agent tool-call loops and authorization regression. Each scenario provides a timeline, symptoms and evidence artifacts. Investigation sessions persist selected evidence, hypotheses, root cause, mitigation, validation plan and postmortem. State transitions are gated (`investigating` → `mitigated` → `resolved`); resolution requires at least two evidence artifacts and complete written sections. The score is explicitly a report/evidence completeness rubric, not independent proof that the learner's diagnosis or remediation is correct. The incident mentor is deterministic by default and optionally model-assisted.

Endpoints under `/api/v1/engineering-arena/incidents`:
- `GET /` and `GET /{incident_id}` — incident catalog and scenario detail.
- `POST /{incident_id}/sessions`, `GET /sessions`, `GET /sessions/{id}`, `PATCH /sessions/{id}` — persistent investigation workflow.
- `POST /sessions/{id}/mentor` — contextual triage, hypothesis, mitigation, validation or postmortem coaching.

The Docker code sandbox accepts bounded safe relative source paths (up to six directory levels) for Python, C and JavaScript projects. C submissions may include local `.h` headers alongside `.c` sources. Path traversal, hidden path components and host-execution fallback remain blocked.


## Interactive engineering workspaces

- Frontend: Monaco HTML/CSS/JavaScript and JSX editing, isolated live preview, console/error capture and no network/same-origin privileges in the preview frame. JSX syntax editing is available; React runtime mounting is not enabled in the isolated preview.
- ML: CSV parsing, numeric feature selection, deterministic train/test split, train-only standardization, binary logistic regression and confusion/precision/recall/F1 reporting. The local trainer is a teaching baseline, not a production model pipeline.
- RAG: overlap-aware chunking, local lexical ranking and Recall@K, Precision@K and MRR; connect an embedding model/reranker for semantic retrieval evaluation.
- System design: JSON architecture editor with an SVG component-flow canvas, data-store and failure-mode views, weighted structural scoring and optional model advisory.
- Editorial access is gated behind at least one submission attempt and returns pseudocode/flowcharts/complexity rather than a copy-paste solution.
