"""Validate a Landing release-evidence manifest without external dependencies."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REQUIRED_GATES = {
    "integrated_backend_frontend_e2e",
    "guest_actor_boundary",
    "trusted_capability_policy",
    "task_stream_reconnect",
    "companion_voice_lifecycle",
    "security_negative_matrix",
    "privacy_and_retention",
    "accessibility_and_resilience",
    "durability_and_concurrency",
    "supported_device_matrix",
}


class EvidenceError(ValueError):
    pass


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise EvidenceError(message)


def validate_manifest(data: object, *, require_ready: bool = False) -> list[str]:
    _require(isinstance(data, dict), "manifest must be a JSON object")
    assert isinstance(data, dict)
    expected = {"schema_version", "project", "candidate", "generated_at", "workflow_runs", "gates"}
    _require(set(data) == expected, f"top-level keys must be exactly: {', '.join(sorted(expected))}")
    _require(data["schema_version"] == "1.0", "schema_version must be '1.0'")
    _require(data["project"] == "Companion OS Landing", "unexpected project identifier")

    candidate = data["candidate"]
    _require(isinstance(candidate, dict), "candidate must be an object")
    _require(set(candidate) == {"branch", "commit_sha"}, "candidate requires branch and commit_sha only")
    _require(isinstance(candidate["branch"], str) and bool(candidate["branch"].strip()), "candidate.branch is required")
    _require(isinstance(candidate["commit_sha"], str) and bool(SHA_RE.fullmatch(candidate["commit_sha"])), "candidate.commit_sha must be a 40-character lowercase SHA")

    generated_at = data["generated_at"]
    _require(isinstance(generated_at, str), "generated_at must be an ISO-8601 timestamp")
    try:
        parsed_generated_at = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
        _require(parsed_generated_at.utcoffset() is not None, "generated_at must include a timezone")
    except ValueError as exc:
        raise EvidenceError("generated_at must be an ISO-8601 timestamp with timezone") from exc

    workflow_runs = data["workflow_runs"]
    _require(isinstance(workflow_runs, list), "workflow_runs must be an array")
    successful_exact_head = False
    seen_runs: set[int] = set()
    for index, run in enumerate(workflow_runs):
        _require(isinstance(run, dict), f"workflow_runs[{index}] must be an object")
        _require(set(run) == {"run_id", "head_sha", "conclusion", "url"}, f"workflow_runs[{index}] has invalid keys")
        run_id = run["run_id"]
        _require(isinstance(run_id, int) and not isinstance(run_id, bool) and run_id > 0, f"workflow_runs[{index}].run_id must be a positive integer")
        _require(run_id not in seen_runs, f"duplicate workflow run id: {run_id}")
        seen_runs.add(run_id)
        _require(isinstance(run["head_sha"], str) and bool(SHA_RE.fullmatch(run["head_sha"])), f"workflow_runs[{index}].head_sha must be a 40-character lowercase SHA")
        _require(isinstance(run["conclusion"], str) and run["conclusion"] in {"success", "failure", "cancelled", "timed_out", "action_required", "neutral", "skipped", "in_progress", "queued"}, f"workflow_runs[{index}].conclusion is invalid")
        parsed_url = urlparse(run["url"]) if isinstance(run["url"], str) else None
        _require(parsed_url is not None and parsed_url.scheme == "https" and bool(parsed_url.netloc), f"workflow_runs[{index}].url must be an HTTPS URL")
        if run["head_sha"] == candidate["commit_sha"] and run["conclusion"] == "success":
            successful_exact_head = True

    gates = data["gates"]
    _require(isinstance(gates, list) and bool(gates), "gates must be a non-empty array")
    seen_gates: set[str] = set()
    gate_status: dict[str, str] = {}
    for index, gate in enumerate(gates):
        _require(isinstance(gate, dict), f"gates[{index}] must be an object")
        _require(set(gate) == {"id", "category", "required", "status", "evidence", "notes"}, f"gates[{index}] has invalid keys")
        gate_id = gate["id"]
        _require(isinstance(gate_id, str) and bool(gate_id.strip()), f"gates[{index}].id is required")
        _require(gate_id not in seen_gates, f"duplicate gate id: {gate_id}")
        seen_gates.add(gate_id)
        _require(isinstance(gate["category"], str) and gate["category"] in {"integration", "security", "privacy", "accessibility", "resilience", "durability", "concurrency", "device", "release"}, f"gates[{index}].category is invalid")
        _require(isinstance(gate["required"], bool), f"gates[{index}].required must be boolean")
        if gate_id in REQUIRED_GATES:
            _require(gate["required"] is True, f"mandatory gate '{gate_id}' must have required=true")
        _require(isinstance(gate["status"], str) and gate["status"] in {"pass", "fail", "blocked", "not_run"}, f"gates[{index}].status is invalid")
        _require(isinstance(gate["notes"], str), f"gates[{index}].notes must be a string")
        evidence = gate["evidence"]
        _require(isinstance(evidence, list), f"gates[{index}].evidence must be an array")
        for evidence_index, item in enumerate(evidence):
            _require(isinstance(item, dict), f"gates[{index}].evidence[{evidence_index}] must be an object")
            _require(set(item) == {"kind", "ref", "head_sha"}, f"gates[{index}].evidence[{evidence_index}] has invalid keys")
            _require(isinstance(item["kind"], str) and item["kind"] in {"workflow", "test", "manual", "issue", "document"}, f"gates[{index}].evidence[{evidence_index}].kind is invalid")
            _require(isinstance(item["ref"], str) and bool(item["ref"].strip()), f"gates[{index}].evidence[{evidence_index}].ref is required")
            _require(item["head_sha"] is None or (isinstance(item["head_sha"], str) and bool(SHA_RE.fullmatch(item["head_sha"]))), f"gates[{index}].evidence[{evidence_index}].head_sha must be null or a 40-character lowercase SHA")
        if gate["status"] == "pass":
            _require(bool(evidence), f"passing gate '{gate_id}' must cite at least one evidence item")
            _require(any(item["head_sha"] == candidate["commit_sha"] for item in evidence), f"passing gate '{gate_id}' must cite evidence for the exact candidate SHA")
        gate_status[gate_id] = gate["status"]

    missing = REQUIRED_GATES - seen_gates
    _require(not missing, f"missing required release gates: {', '.join(sorted(missing))}")

    if require_ready:
        incomplete = [gate_id for gate_id in sorted(REQUIRED_GATES) if gate_status.get(gate_id) != "pass"]
        _require(not incomplete, f"release evidence is not complete; required gates not passing: {', '.join(incomplete)}")
        _require(successful_exact_head, "no successful GitHub Actions run is recorded for the exact candidate SHA")
    return [
        f"candidate: {candidate['branch']} @ {candidate['commit_sha']}",
        f"workflow runs: {len(workflow_runs)} ({'exact-head success recorded' if successful_exact_head else 'no exact-head success recorded'})",
        f"release gates: {len(gates)} ({sum(1 for gate in gates if gate['status'] == 'pass')} passing)",
        "readiness: READY FOR FINAL REVIEW" if require_ready else "readiness: NOT ASSERTED (structural validation only)",
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--require-ready", action="store_true", help="fail unless all mandatory gates and exact-head CI pass")
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
        for line in validate_manifest(data, require_ready=args.require_ready):
            print(line)
    except (OSError, json.JSONDecodeError, EvidenceError) as exc:
        print(f"release evidence invalid: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
