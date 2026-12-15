# Chat 05 — Guest Access Presentation

**Phase:** 9 — Guest access  
**Status:** Consumer-side guest projection boundary implemented; Chat 06 remains authoritative for identity, policy and authorization.

## Behavior

- The audience input must be the trusted session/policy projection supplied by the composition owner.
- Only the exact values guest and principal are accepted. Missing, unknown or user-controlled audience values fail closed.
- Guest catalogue records continue through the shared Landing v1.0.0 adapter and are accepted only when guest_allowed is true and risk_tier is A0.
- Principal records are still subject to the server-filtered capability response and backend authorization.
- The adapter does not grant access, change permissions, expose private metadata or infer identity.
- Client-side category/search filters remain presentation-only.

## Tests

Covers valid A0 guest entries, rejected non-A0 and guest-disallowed records, principal projection and invalid/missing audience values.

## Ownership

Chat 06 owns guest enforcement and session identity. Chat 00 owns the canonical landing metadata contract. Chat 05 owns only fail-closed presentation normalization.
