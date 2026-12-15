# Landing Release Evidence Record

> Copy this template for each release candidate. Do not include secret values, production user data or private tokens.

## Candidate identity
- Repository:
- Branch:
- Exact source SHA (40 characters):
- Build artifact digest:
- Candidate created at (UTC):

## CI evidence
| Workflow | Run ID / URL | Tested SHA | Conclusion | Notes |
|---|---|---|---|---|
| Backend + PostgreSQL | | | | |
| Frontend build + browser | | | | |
| Landing governance gates | | | | |
| WS-07 integrated E2E/security | | | | |

## Security and configuration
- Secret scan result:
- Production preflight result (pass/fail only; no values):
- Principal/guest isolation result:
- Tenant/raw SQL/background-worker result:
- Prompt injection/retrieval result:
- Capability execution state (must remain disabled unless separately proven):
- Residual findings and owners:

## Data and operations
- Migration version and result:
- Backup timestamp:
- Restore drill result and environment:
- Health/readiness result:
- Monitoring/alert status:
- Rollback artifact/reference:
- Recovery objectives:

## External acceptance evidence
- Device/browser matrix:
- Voice and transcript evidence:
- 3D/model evidence:
- Accessibility evidence:
- Performance profile and measurements:
- Provider/hosting checks:

## Disposition
- Implementation status:
- Technical verification status:
- Approval status (deferred until collective final pass):
- Deployment status:
- Known exclusions:
- Recorded by / timestamp:
