"""Opt-in live Docker runtime tests; run after pulling the pinned runner images."""
import os
import shutil
import subprocess

import pytest

from app.sandbox import run_c, run_javascript, run_python


LIVE_DOCKER = os.getenv("COMPANION_RUN_LIVE_SANDBOX_TESTS") == "1" and shutil.which("docker") is not None
pytestmark = pytest.mark.skipif(not LIVE_DOCKER, reason="live Docker sandbox checks are enabled only in the dedicated CI step")


def _warm_python_container_runtime():
    """Pay one-time cold-start cost before measuring the actual sandbox execution budget."""
    subprocess.run([
        "docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
        "--pids-limit=48", "--memory=128m", "--memory-swap=128m", "--cpus=0.5",
        "--security-opt=no-new-privileges", "--cap-drop=ALL", "--user=65534:65534",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=8m,mode=1777",
        "python:3.12-alpine", "python", "-c", "pass",
    ], capture_output=True, timeout=20, check=True)


def test_live_python_container_enforces_non_root_read_only_and_no_network():
    source = """
import os
import socket
print("UID=" + str(os.getuid()))
try:
    with open("/workspace/main.py", "w", encoding="utf-8") as target:
        target.write("modified")
except OSError:
    print("SOURCE_READ_ONLY")
interfaces = {name for _, name in socket.if_nameindex()}
print("NETWORK_ISOLATED" if interfaces <= {"lo"} else "NETWORK_INTERFACE_PRESENT")
print("python-live-ok")
"""
    _warm_python_container_runtime()
    result = run_python([{"name": "main.py", "content": source}], timeout=8)
    assert result["status"] == "passed", f"status={result['status']} stdout={result['stdout']!r} stderr={result['stderr']!r}"
    assert "UID=65534" in result["stdout"]
    assert "SOURCE_READ_ONLY" in result["stdout"]
    assert "NETWORK_ISOLATED" in result["stdout"]
    assert "NETWORK_INTERFACE_PRESENT" not in result["stdout"]
    assert result["host_fallback"] is False
    assert result["isolation"] == "docker-networkless-readonly-resource-limited"


def test_live_c_compiler_runs_inside_restricted_container():
    source = '#include <stdio.h>\nint main(void) { puts("c-live-ok"); return 0; }\n'
    result = run_c([{"name": "main.c", "content": source}], timeout=8)
    assert result["status"] == "passed", f"status={result['status']} stdout={result['stdout']!r} stderr={result['stderr']!r}"
    assert "c-live-ok" in result["stdout"]
    assert result["host_fallback"] is False


def test_live_javascript_runtime_runs_inside_restricted_container():
    result = run_javascript([{"name": "main.js", "content": 'console.log("js-live-ok");'}], timeout=5)
    assert result["status"] == "passed", f"status={result['status']} stdout={result['stdout']!r} stderr={result['stderr']!r}"
    assert "js-live-ok" in result["stdout"]
    assert result["host_fallback"] is False
