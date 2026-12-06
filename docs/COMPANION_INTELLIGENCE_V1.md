# Companion Intelligence v1 — Curated Knowledge and Conversational Behaviour

## What is added

- A versioned, idempotently seeded knowledge pack in the existing Knowledge Library/RAG corpus.
- Skill atlases for AI/ML and LLM engineering, software/backend/frontend, cloud/platform/SRE, data engineering, cybersecurity, product/UX and emerging systems.
- Human communication guidance covering empathy, emotional intelligence, adaptive tone, humour, and restrained emoji use.
- A leadership playbook covering ownership, delegation, decision quality, collaboration and incident leadership.
- A platform-copilot playbook describing read-before-write, least privilege, verification, auditability and confirmation gates.
- Visual explanation guidance for diagrams, tables, Mermaid-capable clients, plain-text fallbacks and truthful media handling.
- Improved phrase-aware intent routing, explicit follow-up question contracts and a stronger model system prompt for context retention, technical depth and human-centred communication.

## Data quality boundary

The skill atlas is evergreen curriculum and competency guidance, not a live labour-market feed or a ranking of vacancies. The platform must use dated primary sources and fresh job-description sampling before asserting current demand, salary, or hiring-volume claims. Pack version is stored in each seeded knowledge document. Startup seeding updates a document only when the pack version changes and does not duplicate documents on restart.

## Operational boundary

The conversational endpoint does not receive unrestricted platform powers. Existing Agent Runtime tools remain the execution surface, with server-side permission checks and bounded tool schemas. Available write actions are limited to workspace, task, goal, reminder, Academy course and unpublished content-draft creation. Direct writes require `confirm: true`; plan execution retains its explicit confirmation checkpoint. This is deliberately not arbitrary database, filesystem, shell, publishing, payment, account or deployment access. Consequential operations such as publishing, payments, deletion, account/security changes and production deployment require explicit approval and auditable execution. The model must never claim an operation succeeded without a verified tool result.

The current chat UI renders plain text and does not provide a guaranteed GIF or Mermaid renderer. The assistant is instructed to use plain-text diagrams unless a renderer or verified media asset is available. It must not fabricate media URLs.

## Verification

Run:

```bash
cd backend
pytest -q tests/test_companion_intelligence.py
pytest -q
python -m compileall -q app tests
```

A passing unit/API test suite validates local behaviour; it does not prove current market demand, configured-provider quality, browser rendering, or production deployment readiness.


## Continuous evaluation and conversation continuity

- Short follow-up turns are expanded with the latest user topic before local memory, workspace and Knowledge Library retrieval. This deterministic carry-forward improves retrieval context; it is not represented as semantic understanding.
- Explicit action verbs take precedence over broad topic words during intent routing (for example, “explain how to fix my API” routes to engineering).
- CI regression tests cover intent classification, follow-up context carry-forward and retrieval metrics (Recall@k, Precision@k, MRR and hit rate). These are deterministic quality gates; configured-model quality still requires a separately versioned human-reviewed evaluation set.
