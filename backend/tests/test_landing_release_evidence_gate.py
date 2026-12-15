from __future__ import annotations
import importlib.util, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("landing_release_evidence_gate",ROOT/"scripts/landing_release_evidence_gate.py")
gate=importlib.util.module_from_spec(spec); sys.modules[spec.name]=gate; spec.loader.exec_module(gate)
def valid():
    sha="a"*40
    return {"repository":"DHRITII-AS11/companion-os","environment":"production","candidate_sha":sha,
      "artifact_digest":"sha256:"+"b"*64,"deployment_status":"not_deployed","approval_status":"deferred",
      "workflow_runs":{k:{"run_id":"123","conclusion":"success","tested_sha":sha,"url":"https://github.com/example/actions/runs/123"} for k in gate.REQUIRED_RUNS},
      "operations":{k:{"result":"passed","evidence":"evidence/"+k} for k in gate.REQUIRED_OPS}}
class ReleaseEvidenceTests(unittest.TestCase):
    def test_complete_candidate_manifest_passes_structure(self): self.assertEqual(gate.validate_manifest(valid()),[])
    def test_rejects_run_from_different_sha(self):
        data=valid(); data["workflow_runs"]["backend_postgres"]["tested_sha"]="c"*40
        self.assertTrue(any("backend_postgres" in e for e in gate.validate_manifest(data)))
    def test_rejects_missing_restore_or_rollback_evidence(self):
        data=valid(); del data["operations"]["backup_restore"]; del data["operations"]["rollback"]
        errors=gate.validate_manifest(data)
        self.assertTrue(any("backup_restore" in e for e in errors)); self.assertTrue(any("rollback" in e for e in errors))
    def test_rejects_malformed_artifact_digest(self):
        data=valid(); data["artifact_digest"]="latest"
        self.assertTrue(any("artifact_digest" in e for e in gate.validate_manifest(data)))
    def test_rejects_skipped_or_failed_run(self):
        data=valid(); data["workflow_runs"]["ws07_integrated"]["conclusion"]="skipped"
        self.assertTrue(any("ws07_integrated" in e for e in gate.validate_manifest(data)))
    def test_never_infers_deployment_or_approval(self):
        data=valid(); data.pop("approval_status"); data.pop("deployment_status")
        self.assertGreaterEqual(len(gate.validate_manifest(data)),2)
if __name__=="__main__": unittest.main()
