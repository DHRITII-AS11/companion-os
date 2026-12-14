# Contributing to Companion OS

Thank you for considering a contribution. This guide describes the expected workflow so changes remain reviewable, secure and maintainable.

## Before you start

1. Read the project scope and boundaries in [README.md](README.md).
2. Read the relevant architecture and feature documentation in `docs/`.
3. Check open issues and pull requests before starting duplicate work.
4. For substantial changes, open an issue or discussion first so the intended behavior and acceptance criteria are clear.
5. Do not begin work against an obsolete or superseded branch. Use the current `main` branch as the integration baseline unless the maintainers explicitly direct otherwise.

## Development workflow

1. Fork the repository or create a focused branch from the current integration baseline.
2. Keep each pull request limited to one coherent change.
3. Preserve existing API contracts, data ownership boundaries and security controls.
4. Add regression tests for bug fixes and tests for new behavior.
5. Update user-facing documentation, configuration examples and operational notes when behavior changes.
6. Run the relevant checks before requesting review.
7. Describe what changed, why it changed, how it was tested and any remaining limitations.

Suggested branch prefixes:

- `fix/` — bug fixes
- `feat/` — user-facing capabilities
- `docs/` — documentation-only changes
- `test/` — test coverage or test infrastructure
- `chore/` — maintenance and repository tooling
- `security/` — security improvements

## Local checks

Backend:

```bash
cd backend
PYTHONPATH=. python -m pytest -q
python -m compileall -q app
```

Frontend:

```bash
cd frontend
npm ci
npm run test:e2e
npm run build
```

Run the relevant integration checks when changing migrations, Docker execution, OCR, OAuth, payments or external adapters. Some checks require local services or credentials; document clearly when a check could not be run. Do not describe an unverified integration as working.

## Code and design expectations

- Prefer readable, typed and cohesive code over clever abstractions.
- Keep UI states accessible: semantic controls, labels, keyboard operation, visible focus, useful validation and clear loading/empty/error states.
- Avoid breaking changes unless they are necessary and documented.
- Keep secrets and personal data out of source, fixtures, logs, screenshots and pull-request descriptions.
- Do not add telemetry, external AI services, automatic uploads or publishing behavior without explicit product approval and appropriate consent controls.
- Code execution must remain isolated. Never add a host-execution fallback.
- Keep AI-generated recommendations and assessment outputs within their documented confidence and safety boundaries.
- Do not commit generated databases, build output, dependency folders, model weights or generated media.

## Pull requests

A pull request should include:

- A concise problem statement and solution summary.
- Linked issue(s), where applicable.
- Screenshots or a short recording for visible UI changes (avoid private user data).
- Tests and commands executed, including failures or skipped environment-dependent checks.
- Migration, configuration or deployment implications.
- Known limitations and follow-up work.

Maintainers may request changes, additional tests or a narrower scope. Passing CI is necessary but does not replace review of security, accessibility, data integrity and product behavior.

## Security reports

Do not disclose exploitable vulnerabilities in public issues. Follow [SECURITY.md](SECURITY.md) for private reporting guidance.

## Community standards

All contributors are expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
