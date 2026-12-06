# Architecture Decisions

1. Personal single-user product first; no SaaS/multi-user scope for now.
2. Local-first SQLite by default; PostgreSQL via SQLAlchemy URL.
3. Transparent deterministic baseline before model dependency; future model providers must sit behind adapters.
4. Safe bounded agents; no arbitrary shell or code execution in the API process.
5. Finite daily feed; optimize for deliberate completion, not screen time.
6. Draft before publish; live publishing requires authorized platform APIs.
7. 3D companion target; procedural avatar is only a renderer placeholder.
