# Chat 05 — Capability Discovery Performance

**Phase:** 13 — Performance  
**Status:** Search-index reuse and derived-state memoization implemented.

## Optimizations

- Information architecture is memoized by catalogue and curated featured IDs.
- View-derived visible cards, preference ordering, intent ordering, search index and search results are memoized by their inputs.
- Search text is normalized once per ranked catalogue snapshot and reused while the query changes.
- Query length is bounded to 120 characters.
- No fixed catalogue truncation or hidden-card virtualization was introduced because the authoritative catalogue size and pagination contract are not yet available.
- No new network requests, background polling or status refresh loops were added.

## Performance constraints

The current explorer operates on the loaded actor-filtered catalogue page. Server pagination/search and cache lifetimes remain upstream contract concerns. The client must not claim complete server-wide search when only one page is loaded.

## Tests

The test suite includes large-catalogue search/index regression coverage, result completeness and source immutability. Browser profiling and production bundle measurements remain part of final integration acceptance.
