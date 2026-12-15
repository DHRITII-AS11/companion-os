#!/usr/bin/env python3
"""Validate release identity and production environment invariants."""
from __future__ import annotations
import argparse, os, re, sys
from typing import Mapping
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SECRET_NAMES = ("API_TOKEN", "PRINCIPAL_TOKEN_SECRET", "OAUTH_STATE_SECRET", "TOKEN_ENCRYPTION_KEY")
def validate_release_environment(env: Mapping[str, str], profile: str = "metadata") -> list[str]:
    errors = []
    sha = env.get("COMPANION_RELEASE_SHA") or env.get("GITHUB_SHA", "")
    if not SHA_RE.fullmatch(sha): errors.append("COMPANION_RELEASE_SHA/GITHUB_SHA must be an exact 40-character commit SHA")
    if profile == "metadata": return errors
    if env.get("ENVIRONMENT", "").lower() != "production": errors.append("ENVIRONMENT must be production")
    db = env.get("DATABASE_URL", "")
    if not db.startswith(("postgresql://", "postgresql+psycopg://")): errors.append("DATABASE_URL must use PostgreSQL")
    elif not any(v in db for v in ("sslmode=require", "sslmode=verify-full", "ssl=true")): errors.append("DATABASE_URL must explicitly require TLS")
    origins = [v.strip() for v in env.get("CORS_ORIGINS", "").split(",") if v.strip()]
    if not origins or any(v == "*" or not v.startswith("https://") for v in origins): errors.append("CORS_ORIGINS must contain exact HTTPS origins and no wildcard")
    values = []
    for name in SECRET_NAMES:
        value = env.get(name, "")
        if len(value) < 32: errors.append(f"{name} must contain at least 32 characters")
        if value: values.append(value)
    if len(values) != len(set(values)): errors.append("production secrets must be distinct")
    return errors
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("metadata", "production"), default="metadata")
    args = parser.parse_args(argv)
    errors = validate_release_environment(os.environ, args.profile)
    if errors:
        for error in errors: print(f"RELEASE GATE: {error}", file=sys.stderr)
        return 1
    print(f"Release preflight passed ({args.profile}); no deployment was performed.")
    return 0
if __name__ == "__main__": raise SystemExit(main())
