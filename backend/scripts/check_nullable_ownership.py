#!/usr/bin/env python3
"""Audit nullable owner_id columns and ownerless resource rows."""
from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.db import engine  # noqa: E402
from app.ownership_audit import audit_nullable_ownership  # noqa: E402


def main() -> int:
    with engine.connect() as connection:
        report = audit_nullable_ownership(connection)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
