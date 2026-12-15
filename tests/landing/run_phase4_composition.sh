#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# The application resolves Alembic's script_location relative to the process
# working directory. Run from backend so the real migrations/ directory is
# found regardless of where this integration harness is invoked.
cd "$ROOT/backend"
PYTHONPATH="$ROOT/backend${PYTHONPATH:+:$PYTHONPATH}" python -m pytest -q "$ROOT/tests/landing/integration/test_ws00_composition.py"
