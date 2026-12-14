# Changelog

All notable, user-visible changes to Companion OS should be recorded here.

The project is under active development. This changelog begins with the repository professionalization work; it is not a complete historical record of every implementation commit.

## Unreleased

### Added
- Repository contribution guidelines and pull-request guidance.
- Community code of conduct.
- Private vulnerability-reporting instructions.
- Issue forms for bug reports and feature proposals.
- A project changelog.

### Changed
- Reworked the README around product scope, feature boundaries, local development, documentation and contribution paths.
- Pinned frontend dependency declarations to the versions represented by the committed npm lockfile.
- Added standard Playwright test scripts and aligned CI installation with `npm ci`.
- Added npm dependency caching to the frontend CI job.

### Clarified
- The repository has no selected license yet; reuse permissions are not implied.
- A passing CI workflow does not certify production readiness or external integrations.
- No stable platform release is currently published.
