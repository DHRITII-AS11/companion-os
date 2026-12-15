#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
python -m pytest -q tests/landing/test_release_evidence.py
python tests/landing/validate_release_evidence.py tests/landing/release_evidence.template.json
