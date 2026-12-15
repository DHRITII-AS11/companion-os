#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

python scripts/validate_landing_contracts.py
python -m pytest -q tests/landing/test_contract_conformance.py
