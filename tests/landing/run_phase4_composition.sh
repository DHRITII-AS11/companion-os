#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
PYTHONPATH="$ROOT/backend${PYTHONPATH:+:$PYTHONPATH}" python -m pytest -q tests/landing/integration/test_ws00_composition.py
python -m pytest -q tests/landing/test_release_evidence.py
python tests/landing/validate_release_evidence.py tests/landing/release_evidence.template.json
