# Architecture

```text
Personal Companion OS
  React + TypeScript + Three.js UI
                | REST /api/v1
            FastAPI app
     +----------+------------+
     |          |            |
 Personal AI  Domain       Scheduler
 Kernel       Services     Reminders
     |          |
 Chat/Memory  Academy/Daily/Engineering/Creator/Career
     +----------+------------+
          Workflow & Agents
                |
          SQLAlchemy ORM
                |
       SQLite / PostgreSQL
```

Backend responsibilities: `config.py` owns environment configuration; `db.py` owns engine and request-scoped sessions; `models.py` defines persistent entities; `catalog.py` registers modules and agents; `services.py` implements deterministic local services and role-specific artifact handlers; `security.py` applies optional bearer-token checks and secret-field rejection; `main.py` composes APIs, startup seeding and the local reminder scheduler.

Frontend responsibilities: `App.tsx` composes navigation and workflows; `api.ts` centralizes REST access; `Companion3D.tsx` owns the Three.js scene and glTF import; `styles.css` owns responsive visual design.

Domain resources use a typed JSON envelope for flexible personal records. Conversation, memory and workflow data use dedicated tables. This is single-user local-first architecture; future multi-user deployment requires ownership foreign keys and authorization policies.
