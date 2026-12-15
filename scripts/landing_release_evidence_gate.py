#!/usr/bin/env python3
"""Fail-closed structural validator for immutable landing release evidence."""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
SHA = re.compile(r"^[0-9a-f]{40}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
REQUIRED_RUNS = ("backend_postgres", "frontend_browser", "landing_governance", "ws07_integrated")
REQUIRED_OPS = ("migration", "backup_restore", "health_readiness", "monitoring_alert", "rollback", "production_smoke")
def validate_manifest(data: object) -> list[str]:
    errors=[]
    if not isinstance(data, dict): return ["manifest must be a JSON object"]
    if not SHA.fullmatch(str(data.get("candidate_sha",""))): errors.append("candidate_sha must be an exact 40-character lowercase commit SHA")
    if not DIGEST.fullmatch(str(data.get("artifact_digest",""))): errors.append("artifact_digest must be sha256:<64 lowercase hex>")
    if not data.get("repository") or not data.get("environment"): errors.append("repository and environment are required")
    runs=data.get("workflow_runs")
    if not isinstance(runs,dict): errors.append("workflow_runs must be an object"); runs={}
    for key in REQUIRED_RUNS:
        run=runs.get(key)
        if not isinstance(run,dict) or not str(run.get("run_id","")).isdigit() or run.get("conclusion")!="success" or run.get("tested_sha")!=data.get("candidate_sha"):
            errors.append(f"{key} must be successful and bound to candidate_sha")
        elif not str(run.get("url","")).startswith("https://"):
            errors.append(f"{key} must include an HTTPS workflow URL")
    operations=data.get("operations")
    if not isinstance(operations,dict): errors.append("operations must be an object"); operations={}
    for key in REQUIRED_OPS:
        item=operations.get(key)
        if not isinstance(item,dict) or item.get("result")!="passed" or not item.get("evidence"):
            errors.append(f"{key} requires passed result and evidence reference")
    if data.get("deployment_status") not in ("not_deployed","deployed"): errors.append("deployment_status must be explicit")
    if data.get("approval_status") not in ("deferred","approved"): errors.append("approval_status must be explicit")
    return errors
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("manifest",type=Path); a=p.parse_args(argv)
    try: data=json.loads(a.manifest.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError): print("RELEASE EVIDENCE GATE: unreadable or invalid JSON",file=sys.stderr); return 2
    errors=validate_manifest(data)
    if errors:
        for error in errors: print(f"RELEASE EVIDENCE GATE: {error}",file=sys.stderr)
        return 1
    print("Release evidence structure passed; this is not deployment authorization or formal acceptance.")
    return 0
if __name__=="__main__": raise SystemExit(main())
