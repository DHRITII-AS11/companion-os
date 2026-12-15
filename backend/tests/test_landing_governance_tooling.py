from __future__ import annotations
import importlib.util, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
secret_scan = load_script("landing_secret_scan", "landing_secret_scan.py")
release_gate = load_script("landing_release_gate", "landing_release_gate.py")
docs_gate = load_script("landing_docs_gate", "landing_docs_gate.py")
class LandingSecretScannerTests(unittest.TestCase):
    def test_configured_canary_is_detected_without_returning_value(self):
        canary = "CANARY_" + "x" * 40
        findings = secret_scan.scan_text("response body: " + canary, [canary])
        self.assertEqual(findings, ["configured-canary"])
        self.assertNotIn(canary, repr(findings))
    def test_private_key_marker_is_detected(self):
        self.assertIn("private-key", secret_scan.scan_text("-----BEGIN PRIVATE KEY-----"))
    def test_known_credential_shapes_are_detected(self):
        aws_key = "AKIA" + "A" * 16
        github_token = "ghp_" + "b" * 30
        self.assertIn("aws-access-key", secret_scan.scan_text(aws_key))
        self.assertIn("github-token", secret_scan.scan_text(github_token))
    def test_scanner_reports_rule_without_secret_contents(self):
        canary = "CANARY_" + "z" * 40
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "runtime.log"
            path.write_text("credential=" + canary, encoding="utf-8")
            findings = secret_scan.scan_paths([Path(temp)], [canary])
        self.assertEqual(findings[0][2], "configured-canary")
        self.assertNotIn(canary, repr(findings))
    def test_safe_placeholder_is_not_flagged(self):
        self.assertEqual(secret_scan.scan_text('API_TOKEN="replace-me"'), [])
class LandingReleaseGateTests(unittest.TestCase):
    def test_metadata_requires_exact_commit_sha(self):
        self.assertEqual(release_gate.validate_release_environment({"GITHUB_SHA": "a" * 40}), [])
        self.assertTrue(release_gate.validate_release_environment({"GITHUB_SHA": "main"}))
    def test_production_requires_tls_and_distinct_strong_secrets(self):
        env = {"GITHUB_SHA":"b"*40,"ENVIRONMENT":"production",
        "DATABASE_URL":"postgresql+psycopg://user:pass@db.example/app?sslmode=require",
        "CORS_ORIGINS":"https://app.example","API_TOKEN":"a"*40,
        "PRINCIPAL_TOKEN_SECRET":"b"*40,"OAUTH_STATE_SECRET":"c"*40,"TOKEN_ENCRYPTION_KEY":"d"*40}
        self.assertEqual(release_gate.validate_release_environment(env,"production"), [])
        env["CORS_ORIGINS"]="*"
        self.assertTrue(release_gate.validate_release_environment(env,"production"))
    def test_production_rejects_shared_secrets_and_non_tls_database(self):
        env = {"GITHUB_SHA":"c"*40,"ENVIRONMENT":"production",
        "DATABASE_URL":"postgresql+psycopg://user:pass@db.example/app",
        "CORS_ORIGINS":"https://app.example","API_TOKEN":"x"*40,
        "PRINCIPAL_TOKEN_SECRET":"x"*40,"OAUTH_STATE_SECRET":"y"*40,"TOKEN_ENCRYPTION_KEY":"z"*40}
        errors = release_gate.validate_release_environment(env,"production")
        self.assertTrue(any("TLS" in error for error in errors))
        self.assertTrue(any("distinct" in error for error in errors))
class LandingDocsGateTests(unittest.TestCase):
    def test_docs_gate_reports_missing_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertGreaterEqual(len(docs_gate.validate(Path(temp))), 9)
if __name__ == "__main__":
    unittest.main()
