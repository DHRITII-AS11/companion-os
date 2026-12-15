#!/usr/bin/env python3
"""Check that the landing governance documentation set is complete."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "docs/landing/PROJECT_STATUS.md",
    "docs/landing/PHASE_7_SECURITY_AND_AI_GOVERNANCE_PLAN.md",
    "docs/landing/PHASE_7_LIVE_SECURITY_AUDIT.md",
    "docs/landing/PHASE_7_ROUTE_AND_PERSISTENCE_INVENTORY.md",
    "docs/landing/PHASE_8_QA_AND_ACCEPTANCE_IMPLEMENTATION.md",
    "docs/landing/PHASE_9_RELEASE_AND_DEPLOYMENT_IMPLEMENTATION.md",
    "docs/landing/PHASE_10_DOCUMENTATION_AND_PROJECT_MEMORY.md",
    "docs/landing/RELEASE_EVIDENCE_TEMPLATE.md",
    "docs/landing/RELEASE_EVIDENCE_MANIFEST.example.json",
    "docs/landing/ACCEPTANCE_EVIDENCE_TEMPLATE.md",
    "docs/landing/SECURITY_FINDINGS_REGISTER.md",
    "docs/landing/README.md",
    "docs/landing/workstreams/README.md",
    "docs/landing/workstreams/WORKSTREAM_STATUS_TEMPLATE.md",
    "docs/landing/decisions/ADR_TEMPLATE.md",
    "docs/landing/decisions/ADR-001-trust-boundaries-and-release-evidence.md",
)
def validate(root: Path = ROOT) -> list[str]:
    errors=[]
    for rel in REQUIRED:
        path=root/rel
        if not path.is_file(): errors.append(f"missing required artifact: {rel}")
        elif path.stat().st_size==0: errors.append(f"empty required artifact: {rel}")
    status=root/"docs/landing/PROJECT_STATUS.md"
    if status.exists():
        content=status.read_text(encoding="utf-8")
        for phase in ("Phase 7","Phase 8","Phase 9","Phase 10"):
            if phase not in content and f"| {phase.split()[-1]} |" not in content:
                errors.append(f"PROJECT_STATUS.md does not reference {phase}")
    workstreams=root/"docs/landing/workstreams/README.md"
    if workstreams.exists():
        content=workstreams.read_text(encoding="utf-8")
        for ws in range(1,8):
            if f"WS-0{ws}" not in content: errors.append(f"workstream register missing WS-0{ws}")
    return errors
def main() -> int:
    errors=validate()
    if errors:
        for error in errors: print(f"DOCS GATE: {error}",file=sys.stderr)
        return 1
    print("Landing documentation integrity gate passed.")
    return 0
if __name__=="__main__": raise SystemExit(main())
