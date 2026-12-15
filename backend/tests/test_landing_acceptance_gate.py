from __future__ import annotations
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("landing_acceptance_gate", ROOT / "scripts/landing_acceptance_gate.py")
gate = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(gate)


def valid_manifest():
    return {
        "repository": "DHRITII-AS11/companion-os",
        "branch": "integration-candidate",
        "commit_sha": "a" * 40,
        "workflow_run_id": 123456,
        "environment": "ci-linux",
        "journeys": [
            {"id": journey_id, "status": "passed", "command": "pytest tests/landing",
             "tests_passed": 1, "tests_failed": 0, "tests_skipped": 0,
             "artifacts": [f"artifacts/{journey_id}.xml"]}
            for journey_id in gate.JOURNEYS
        ],
    }


class LandingAcceptanceGateTests(unittest.TestCase):
    def test_complete_exact_head_manifest_passes(self):
        self.assertEqual(gate.validate_manifest(valid_manifest()), [])

    def test_missing_journey_fails(self):
        manifest = valid_manifest()
        manifest["journeys"].pop()
        self.assertTrue(any("missing journey" in error for error in gate.validate_manifest(manifest)))

    def test_skipped_or_failed_journey_fails(self):
        manifest = valid_manifest()
        manifest["journeys"][0]["tests_skipped"] = 1
        self.assertTrue(any("zero failures/skips" in error for error in gate.validate_manifest(manifest)))

    def test_duplicate_and_unknown_journey_fail(self):
        manifest = valid_manifest()
        manifest["journeys"].append(dict(manifest["journeys"][0]))
        self.assertTrue(any("duplicate journey" in error for error in gate.validate_manifest(manifest)))
        manifest["journeys"][-1]["id"] = "AG-99"
        self.assertTrue(any("unknown journey" in error for error in gate.validate_manifest(manifest)))

    def test_invalid_sha_and_missing_artifact_fail(self):
        manifest = valid_manifest()
        manifest["commit_sha"] = "main"
        manifest["journeys"][0]["artifacts"] = []
        errors = gate.validate_manifest(manifest)
        self.assertTrue(any("exact 40-character" in error for error in errors))
        self.assertTrue(any("evidence artifact" in error for error in errors))

    def test_formal_acceptance_is_not_inferred(self):
        manifest = valid_manifest()
        manifest["formal_acceptance"] = True
        self.assertEqual(gate.validate_manifest(manifest), [])


if __name__ == "__main__":
    unittest.main()
