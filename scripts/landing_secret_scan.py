#!/usr/bin/env python3
"""Scan selected text artifacts for high-confidence credential leakage."""
from __future__ import annotations
import argparse, os, re, sys
from pathlib import Path
from typing import Iterable
MAX_FILE_BYTES = 50 * 1024 * 1024
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache"}
TEXT_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env", ".md", ".txt", ".html", ".css", ".map", ".sh", ".sql", ".xml", ".lock", ".log", ".trace", ".out", ".pem", ".crt"}
RULES = (
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
)
def scan_text(text: str, canaries: Iterable[str] = ()) -> list[str]:
    findings = [rule for rule, pattern in RULES if pattern.search(text)]
    if any(value and value in text for value in canaries):
        findings.append("configured-canary")
    return findings
def iter_files(paths: Iterable[Path]):
    seen: set[Path] = set()
    for root in paths:
        if not root.exists(): continue
        candidates = [root] if root.is_file() else root.rglob("*")
        for path in candidates:
            if not path.is_file() or path in seen or any(part in SKIP_DIRS for part in path.parts): continue
            if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {".env", "Dockerfile"}: continue
            seen.add(path)
            yield path
def scan_paths(paths: Iterable[Path], canaries: Iterable[str] = ()) -> list[tuple[str, int, str]]:
    findings = []
    for path in iter_files(paths):
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                findings.append((str(path), 0, "oversized-file-skipped")); continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            findings.append((str(path), 0, "unreadable-file")); continue
        for line_number, line in enumerate(text.splitlines(), 1):
            for rule in scan_text(line, canaries): findings.append((str(path), line_number, rule))
    return findings
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args(argv)
    canaries = [v for v in os.environ.get("LANDING_SECRET_CANARIES", "").splitlines() if v]
    findings = scan_paths([Path(v) for v in args.paths], canaries)
    for path, line, rule in findings: print(f"{path}:{line}: {rule}")
    if findings:
        print(f"Secret scan failed: {len(findings)} finding(s); matched values are redacted.", file=sys.stderr)
        return 1
    print("Secret scan passed.")
    return 0
if __name__ == "__main__": raise SystemExit(main())
