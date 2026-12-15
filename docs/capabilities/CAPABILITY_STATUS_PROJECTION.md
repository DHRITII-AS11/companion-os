# Chat 05 — Read-only Capability Status

**Phase:** 8 — Agent status  
**Status:** Consumer-side status validation and projection implemented; upstream Chat 03/runtime transport remains an integration dependency.

## Contract boundary

The existing Chat 05 card model supports a nullable status with sourceId, state and updatedAt. This phase adds a Chat 05-local association shape containing capabilityId plus those three status fields. It is an adapter input for already-persisted read-only state, not a new Chat 03 event schema, API endpoint or runtime status source.

## Behavior

- Requires exact fields, bounded identifiers/state text and a parseable timestamp.
- Rejects malformed arrays, duplicate capability IDs and arrays above 5,000 records atomically.
- Merges only into already-known cards; unknown capability IDs cannot create catalogue entries.
- Preserves existing card state when no status is supplied.
- Does not create, update, infer, poll or persist task/agent/plan status.
- Does not display synthetic progress or translate unknown state names into fabricated lifecycle states.

## Tests

Covers valid persisted state, malformed/extra fields, duplicate associations, unknown capability IDs, missing status and catalogue retention.

## Integration dependency

Chat 03 and the canonical runtime producer must publish the approved read-only status transport and association semantics before the composition owner wires live data.
