# Security Policy

## Supported versions

Companion OS is under active development. Security fixes are currently evaluated against the latest code on the default branch. No stable release or long-term-support branch is currently published.

## Reporting a vulnerability

**Please do not report exploitable vulnerabilities in public GitHub issues, discussions or pull requests.**

Use GitHub's private vulnerability reporting feature for this repository (Security → Advisories → Report a vulnerability) when it is enabled. If private reporting is unavailable, contact the repository owner through the email address listed on the GitHub profile and include:

- A concise description and potential impact.
- Affected component, file or API route.
- Reproduction steps or a minimal proof of concept.
- Any relevant logs with credentials, tokens and personal data removed.
- Suggested mitigation, if known.

Do not access, modify, delete or exfiltrate other people's data while investigating a suspected issue. Stop testing if you encounter data that is not yours.

## Response expectations

The maintainers will acknowledge a report when reasonably possible, assess severity and reproducibility, coordinate a fix, and agree on disclosure timing with the reporter. This is a best-effort policy; no response-time SLA is currently offered.

## Security-sensitive areas

Please pay particular attention to:

- Authentication, principal ownership and token lifecycle.
- Secrets, OAuth credentials and payment-provider webhooks.
- File uploads, PDF processing and media handling.
- Docker sandbox isolation and resource limits.
- Database migrations, backups and restore operations.
- Cross-origin configuration, reverse proxies and production headers.

For deployment controls and known boundaries, see [docs/SECURITY.md](docs/SECURITY.md).
