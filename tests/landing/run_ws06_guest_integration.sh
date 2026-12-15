#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
PYTHONPATH="$ROOT/backend${PYTHONPATH:+:$PYTHONPATH}" python -m pytest -q tests/landing/integration/test_ws06_guest_boundary.py
