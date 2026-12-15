# Independent security assessment — external release gate

**Status: NOT COMPLETED — requires an independent qualified third party.**

An internal implementation review, automated test suite, or AI-generated checklist cannot be represented as an independent penetration test or security certification. No report, attestation, or assessor identity is claimed by this repository.

## Required assessor independence
Engage a qualified security firm or practitioner who did not implement the controls under review. Agree a written rules-of-engagement document, test window, target environment, permitted techniques, data-handling requirements, emergency contacts and evidence-retention period before testing.

## Minimum scope
1. Authentication: principal provisioning, token signing/validation, expiry, replay, rotation, revocation, inactive identities and secret separation.
2. Authorization: complete API route inventory, object-level ownership, nested-resource parent checks, IDOR/BOLA, cross-principal reads/writes and file-download boundaries.
3. Database: ORM identity-map isolation, raw SQL/text query bypasses, bulk updates/deletes, transaction context leakage, migration constraints and tenant/owner foreign keys.
4. Web/API: injection, SSRF, request smuggling, CORS/CSRF, host-header handling, rate-limit bypass, upload parsing, path traversal, secrets exposure and error leakage.
5. Integrations: OAuth state/replay, token encryption, webhook signature/replay and external side-effect idempotency.
6. Runtime/deployment: TLS, headers, environment secrets, container/sandbox isolation, dependency and build provenance, logging/monitoring, backup access and restore controls.
7. Android client: token storage and lifecycle, exported components, cleartext policy, certificate/TLS validation, sensitive logging, backup leakage and API authorization.

## Required deliverables
- Dated methodology and scope, tool/version inventory and tested commit/deployment identifiers.
- Findings with severity, affected asset, reproducible evidence, impact and remediation.
- Retest evidence for every Critical/High finding and an explicit residual-risk statement.
- Signed final report and assessor identity/credentials, subject to agreed confidentiality.

## Release acceptance
This gate remains blocked until the independent report is received, all Critical/High findings are fixed and independently retested, and the release owner records formal risk acceptance for any remaining findings. Do not mark the platform security-assessed before then.
