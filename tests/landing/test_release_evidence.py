from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).with_name("validate_release_evidence.py")
spec = importlib.util.spec_from_file_location("release_evidence", MODULE_PATH)
release_evidence = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(release_evidence)

TEMPLATE = Path(__file__).with_name("release_evidence.template.json")


def _manifest():
    import json
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))


def _ready_manifest():
    data = _manifest()
    sha = "a" * 40
    data["candidate"] = {"branch": "release/candidate", "commit_sha": sha}
    data["workflow_runs"] = [{
        "run_id": 12345,
        "head_sha": sha,
        "conclusion": "success",
        "url": "https://github.com/example/repo/actions/runs/12345",
    }]
    for gate in data["gates"]:
        gate["status"] = "pass"
        gate["evidence"] = [{"kind": "test", "ref": "exact-head test evidence", "head_sha": sha}]
    return data


def test_template_is_structurally_valid_but_not_release_ready():
    report = release_evidence.validate_manifest(_manifest())
    assert "readiness: NOT ASSERTED (structural validation only)" in report[-1]
    with pytest.raises(release_evidence.EvidenceError, match="not complete"):
        release_evidence.validate_manifest(_manifest(), require_ready=True)


def test_all_required_gates_and_exact_head_ci_allow_ready_report():
    report = release_evidence.validate_manifest(_ready_manifest(), require_ready=True)
    assert report[-1] == "readiness: READY FOR FINAL REVIEW"


@pytest.mark.parametrize("mutation, message", [
    (lambda data: data["candidate"].update(commit_sha="not-a-sha"), "candidate.commit_sha"),
    (lambda data: (data["gates"][0].update(status="pass"), data["gates"][0].update(evidence=[])), "must cite at least one evidence"),
    (lambda data: data["gates"][0].update(status="unknown"), "status is invalid"),
    (lambda data: data["gates"].append(copy.deepcopy(data["gates"][0])), "duplicate gate id"),
])
def test_invalid_evidence_is_rejected(mutation, message):
    data = _ready_manifest()
    mutation(data)
    with pytest.raises(release_evidence.EvidenceError, match=message):
        release_evidence.validate_manifest(data)


def test_passing_gate_cannot_cite_different_candidate_sha():
    data = _ready_manifest()
    data["gates"][0]["evidence"][0]["head_sha"] = "b" * 40
    with pytest.raises(release_evidence.EvidenceError, match="exact candidate SHA"):
        release_evidence.validate_manifest(data)


def test_ready_requires_successful_workflow_on_exact_candidate_sha():
    data = _ready_manifest()
    data["workflow_runs"][0]["head_sha"] = "b" * 40
    with pytest.raises(release_evidence.EvidenceError, match="no successful GitHub Actions run"):
        release_evidence.validate_manifest(data, require_ready=True)


def test_non_string_enum_values_fail_with_validation_error_not_runtime_type_error():
    data = _ready_manifest()
    data["gates"][0]["status"] = []
    with pytest.raises(release_evidence.EvidenceError, match="status is invalid"):
        release_evidence.validate_manifest(data)

    data = _ready_manifest()
    data["workflow_runs"][0]["conclusion"] = {}
    with pytest.raises(release_evidence.EvidenceError, match="conclusion is invalid"):
        release_evidence.validate_manifest(data)


def test_generated_at_requires_timezone():
    data = _ready_manifest()
    data["generated_at"] = "2026-12-15T12:00:00"
    with pytest.raises(release_evidence.EvidenceError, match="timezone"):
        release_evidence.validate_manifest(data)


def test_mandatory_gate_cannot_be_downgraded_to_optional():
    data = _ready_manifest()
    data["gates"][0]["required"] = False
    with pytest.raises(release_evidence.EvidenceError, match="must have required=true"):
        release_evidence.validate_manifest(data)


def test_duplicate_workflow_run_ids_are_rejected():
    data = _ready_manifest()
    data["workflow_runs"].append(copy.deepcopy(data["workflow_runs"][0]))
    with pytest.raises(release_evidence.EvidenceError, match="duplicate workflow run id"):
        release_evidence.validate_manifest(data)


def test_workflow_run_url_must_be_https_with_host():
    data = _ready_manifest()
    data["workflow_runs"][0]["url"] = "https:///missing-host"
    with pytest.raises(release_evidence.EvidenceError, match="must be an HTTPS URL"):
        release_evidence.validate_manifest(data)


def test_json_schema_marks_every_mandatory_gate_as_required():
    import json
    schema_path = Path(__file__).with_name("release_evidence.schema.json")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    gate_schema = schema["properties"]["gates"]["items"]
    rule = gate_schema["allOf"][0]
    assert set(rule["if"]["properties"]["id"]["enum"]) == release_evidence.REQUIRED_GATES
    assert rule["then"]["properties"]["required"]["const"] is True
