# Capability Discovery Gap Analysis

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

| Gap | Evidence / impact | Owner | Planned resolution |
|---|---|---|---|
| No canonical public capability metadata projection on baseline | Chat 03 PR #44 deliberately keeps projection empty/fail-closed pending shared seam | Chat 00 + Chat 03; Chat 05 consumer | Phase 1 define presentation contract; Phase 2 adapter/registry integration after shared contract exists |
| No public landing on audited main | `frontend/src/App.tsx` is authenticated workspace; landing PR stack is separate | Landing integration / Chat 07 | Integrate against the agreed landing route and avoid conflicts |
| Workspace labels are not public product truth | Navigation may include incomplete/internal surfaces | Chat 05 | Evidence-backed catalogue with maturity and exposure fields |
| Guest visibility policy unresolved | Existing APIs use `require_local_access`; frontend filtering cannot enforce access | Chat 06 | Use actor/guest contract; server rejects unauthorized operations |
| Chat 03 intent/recommendation contract unresolved | No stable contract confirmed in the audited baseline | Chat 03 | Adapter to approved objective and recommendation schema |
| Chat 02 card design contract dependency | Card tokens/primitives must match shared landing design | Chat 02 | Build semantic structure and adapter first; apply approved design tokens in Phase 4 |
| Operational status projection incomplete for card use | Persisted plans/tasks/executions exist, but no unified card projection confirmed | Chat 03 / Chat 00 | Project only persisted states with source IDs and timestamps |
| Capability maturity claims are inconsistent | Test files exist but static audit did not run them; public/guest availability unproven | Chat 05 + owners | Maintain explicit maturity dimensions and evidence references |
| Search taxonomy not established | No canonical discovery facets confirmed | Chat 05 | Define taxonomy from registry metadata in Phase 11 |
| Personalization consent and persistence contract unresolved | Daily OS has consent-aware data, but general landing preference policy not established | Chat 00 / Chat 06 / Chat 03 | Use approved consent and preference contract in Phase 10 |

## Product requirements captured

- Featured capabilities: curated high-signal subset.
- Adaptive recommendations: intent/objective can change ordering and emphasis.
- Complete ecosystem explorer: always available; recommendations must not hide other public capabilities.
- Recommendation example: “I want to build an AI startup” may prioritize Project Forge, Engineering Lab, AI Agents, Knowledge Hub and Creator Studio, but only when each is eligible and accurately described.
- Specialist catalogue entries are not automatically standalone products.
- Cards distinguish: discoverable, previewable, sign-in required, unavailable, and action requiring confirmation.
- Never invent progress, completion, online state, execution state, or capability availability.

## Risk controls

- Fail closed on unknown exposure/access fields.
- Do not expose internal-only capability identifiers or private metadata to anonymous visitors.
- Do not let client-provided intent or card IDs authorize backend actions.
- No automatic execution from a recommendation or card click.
- No copy that promises external publishing, integration, or model/tool access unless the corresponding route and policy prove it.
