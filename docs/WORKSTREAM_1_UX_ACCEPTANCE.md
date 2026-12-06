# Workstream 1 — User Experience & Application Interface

**Scope:** Complete the five UX concepts before moving to Workstream 2.  
**Implementation branch:** `feature/workstream-1-ux-completion`  
**Source baseline:** `import/companion-os-source`

## Concept 1 — Application Navigation

- [x] URL-backed hash routes for all 18 primary navigation destinations.
- [x] Direct-link route initialization and active-page `aria-current="page"`.
- [x] Browser back/forward synchronization without adding duplicate history entries.
- [x] Unknown-route fallback to Overview with an explanatory notice.
- [x] Navigation callback propagation into nested Daily OS workflows.
- [x] Application error boundary with a recoverable reload action.
- [x] Responsive horizontal navigation at tablet/mobile widths.
- [x] Primary navigation landmark and keyboard-visible focus styles.

## Concept 2 — Dashboard & Home

- [x] Overview statistics from the analytics API.
- [x] Live goal, workspace, reminder and learning-feed panels.
- [x] Empty states with actionable navigation into the relevant workflows.
- [x] Progress values and item metadata rendered from persisted resource records.
- [x] Dashboard shortcuts to Today's Plan, Agents, Companion, Academy, Engineering Lab, Creator Studio, Growth and Workspaces.
- [x] Refresh action disabled while a refresh is already running.
- [x] Dashboard request failures surfaced through the application alert region.

## Concept 3 — Functional Interface

- [x] Core dashboard and navigation actions invoke real application workflows.
- [x] Growth goal and reminder forms validate input and call the resource API.
- [x] Mission form prevents empty submissions and runs the guided mission workflow.
- [x] Daily OS navigation is passed through the URL-aware navigation handler.
- [x] Daily feed generation prevents duplicate submission while in progress and reports failures.
- [x] Notification popover exposes expanded state, a named region, Escape dismissal and focus restoration.
- [x] Application-level success/error messages use polite/assertive live regions and can be dismissed.
- [x] Existing domain components retain their feature-specific form, upload, search, filter and action handlers; provider/credential-gated operations remain subject to their own workstream acceptance.

## Concept 4 — API Communication

- [x] Centralized transport for JSON requests and raw `Response` workflows.
- [x] Configurable API base URL through `VITE_API_BASE_URL`.
- [x] Bearer token header when a local API token is present, without overwriting an explicit authorization header.
- [x] Per-request correlation ID through `X-Request-ID`.
- [x] JSON content type applied only to JSON-style bodies; multipart boundaries are left to the browser.
- [x] Multipart, Blob/binary request bodies and raw binary/download responses supported.
- [x] Normalized API errors include HTTP status and request ID.
- [x] Network failures, caller cancellation and timeout failures have distinct user-facing messages.
- [x] 204/205 responses handled without attempting JSON parsing.
- [x] JSON response content type checked before parsing.

## Concept 5 — Accessibility

- [x] Skip-to-main-content link and focusable main landmark.
- [x] Visible `:focus-visible` treatment for keyboard-operated controls.
- [x] Navigation landmark, current-page semantics and accessible icon-only action names.
- [x] Notification region state and keyboard dismissal with focus restoration.
- [x] Error and success announcements through live regions.
- [x] Reduced-motion preference respected.
- [x] 3D companion gracefully degrades with an accessible fallback when WebGL is unavailable.
- [x] Responsive layout smoke test at a 390px viewport.
- [x] Dark and light theme text contrast corrections, verified by axe WCAG 2.1 A/AA scans.

## Automated acceptance coverage

The frontend CI job runs the UX contract smoke script, Playwright browser tests with Chromium, axe accessibility scans and the production TypeScript/Vite build.

Covered browser workflows include (17 Playwright cases):

1. Navigation URL state, active route and browser back/forward.
2. Persisted dashboard goals, projects, reminders and learning items.
3. Skip link, notification Escape handling and focus restoration.
4. Overview WCAG 2.1 A/AA scan.
5. Backend failure announcement and application-shell recovery.
6. Mobile viewport overflow.
7. API bearer auth, request IDs and multipart boundary handling.
8. Caller cancellation.
9. WCAG 2.1 A/AA scans across Daily OS, Intelligence Hub, Workspaces and Agents.
10. Light-theme WCAG AA contrast.
11. Growth goal and reminder form persistence.
12. API timeout handling and binary download response handling.
13. All 18 primary navigation destinations render without an application error boundary.
14. Unknown navigation hashes recover to Overview and announce the fallback.
15. Growth goal/reminder form validation and persisted API submissions.
16. Mission form prevents empty submissions and executes the guided mission workflow.
17. 3D companion fallback when WebGL is unavailable.

The UX contract smoke script also verifies the 18 navigation destinations and critical routing, API and accessibility contracts.

## Acceptance gate

A CI pass is required on the final Workstream 1 commit. The CI workflow additionally runs the existing backend regression, Docker sandbox isolation, scanned-PDF OCR, SQLite migration and PostgreSQL migration suites to ensure the frontend changes do not regress the platform.

External provider credentials, live OAuth grants, production email/push delivery and deployment infrastructure are intentionally not treated as Workstream 1 acceptance criteria.
