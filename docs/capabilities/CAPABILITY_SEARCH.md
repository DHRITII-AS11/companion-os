# Chat 05 — Capability Search

**Phase:** 11 — Search  
**Status:** Local search over the currently loaded, server-filtered catalogue implemented.

## Behavior

- Search matches title, summary, category and tags.
- Query is NFKC-normalized, lowercased, control-character-stripped, whitespace-collapsed and bounded to 120 characters.
- Multiple terms use AND semantics.
- Empty/invalid input returns the current view unchanged.
- Search operates on the already loaded and policy-filtered cards. It does not claim server-wide coverage when pagination is incomplete.
- Search does not call runtime/module APIs, add catalogue entries or grant access.
- The complete explorer remains available; a query only narrows the current presentation view.

## Tests

Covers title/description/tag/category matching, multi-term behavior, empty and non-string queries, normalization and query-length bounds.

## Integration dependency

A canonical server-side search endpoint and cursor contract are not published in the reviewed Landing v1.0.0 contract. A future composition owner may replace local search with the approved catalogue transport while preserving these presentation semantics.
