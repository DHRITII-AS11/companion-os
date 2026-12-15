# Chat 06 — Workspace and Tenant Isolation Audit

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

## Existing model

Companion OS does not currently expose a separate relational Workspace aggregate in the inspected model set. A personal workspace is represented by a `Resource` row with `resource_type="workspace"` and a principal `owner_id`.

The canonical identity is `UserIdentity`. The workspace bootstrap helper is:

```python
seed_personal_workspace(db, owner_id)
```

It creates a private workspace record when one does not exist and includes a narrowly scoped legacy adoption path for the ownerless local workspace.

## Ownership enforcement observed

### ORM query scope

`backend/app/db.py` installs `do_orm_execute` criteria for owned models, including Resource, Conversation, Memory, Workflow, Message, WorkflowStep, activity records, business ledger entries, notifications and security audit events.

Resource reads permit only the current owner's resources and explicitly classified shared catalogue resource types. Resource update/delete filtering is stricter and targets the current owner.

### Flush-time ownership

The `before_flush` hook assigns the active principal to new owned rows when the owner is absent. It checks Message -> Conversation and WorkflowStep -> Workflow parent ownership. Shared catalogue records are protected from ordinary mutation/deletion.

### Database referential integrity

Migration `0010_owner_identity_foreign_keys.py` adds identity foreign keys for its declared set of owned tables, after checking for orphaned owner IDs. Later migrations add additional owner-scoped records and constraints.

## Risks and limitations

1. SQLAlchemy ORM loader criteria are not a universal database row-level security boundary. Raw SQL text, direct Core statements, external scripts and other database clients can bypass ORM criteria.
2. The before-flush guard protects the listed ORM object types and child relationships; it does not automatically prove ownership for every domain model or nested resource introduced elsewhere.
3. `Session.get` refreshes selected scoped entities when a principal context is present, but identity-map behavior and principal-context switching still require targeted tests.
4. Foreign keys prove that an owner exists, not that the current request is authorized to access that owner's row.
5. `Resource` is a polymorphic container. Managed resource types must continue to use dedicated domain APIs where invariants require it.
6. `SecurityAuditEvent` appears in principal-scoped query criteria; operational audit access should be explicitly defined as tenant-local or administrator-only. The current audit endpoint is principal-authenticated, not a documented platform-admin role.
7. The current workspace representation does not provide a verified multi-member membership/role model. Do not assume workspace collaboration or team membership exists.
8. Guest-to-user conversion must not transfer guest data merely because the browser presents a guest ID. The backend must prove possession of the guest session, bind conversion to the authenticated account, prevent replay and explicitly define which guest-owned records are eligible for transfer.

## Required verification

- Enumerate all models containing `owner_id`, all foreign keys and all ORM event-covered models.
- Inventory every raw SQL/Core statement and classify whether it reads or mutates tenant-owned data.
- Test direct identifier substitution for every nested resource route.
- Test cross-tenant parent/child insert and mutation behavior.
- Test deletes, bulk updates/deletes, relationship cascades and identity-map reuse.
- Verify scheduler, background tasks, media processing and OAuth callbacks set the intended principal context.
- Verify migrations against both SQLite and PostgreSQL.
- Add database-level row-level security only if the chosen deployment model supports it and operational policy can maintain it.

## Guest isolation design constraints

Guest principal, registered principal and workspace owner must remain distinct concepts.

A guest trial must have:
- A server-generated opaque guest identity.
- A short-lived, signed or opaque session credential with revocation/expiry semantics.
- Server-side quota counters and expiry state.
- Explicit allowlisted capabilities/routes.
- No access to registered-user private records.
- No administrative credential path.
- Conversion proof bound to the current guest session and authenticated account.
- Atomic, idempotent, replay-resistant conversion.
- Explicit consent and retention for any data migration.
- A backend ownership reassignment operation with strict eligibility rules, not a client-side owner_id update.

No guest implementation is present in the inspected main baseline.
