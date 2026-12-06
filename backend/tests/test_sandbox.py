import pytest
from app.sandbox import run_python, SandboxInputError

def test_sandbox_rejects_path_traversal_before_runtime():
    with pytest.raises(SandboxInputError):
        run_python([{"name": "../main.py", "content": "print('no')"}])

def test_sandbox_requires_entrypoint():
    with pytest.raises(SandboxInputError):
        run_python([{"name": "solution.py", "content": "print('ok')"}])

def test_sandbox_rejects_duplicate_files():
    with pytest.raises(SandboxInputError):
        run_python([{"name": "main.py", "content": "1"}, {"name": "main.py", "content": "2"}])

def test_sandbox_invokes_docker_with_isolation_and_no_host_fallback(monkeypatch):
    import io
    import app.sandbox as sandbox
    captured = {}
    monkeypatch.setattr(sandbox.shutil, "which", lambda _: "/usr/bin/docker")
    class FakeProcess:
        def __init__(self, command, **kwargs):
            captured["command"] = command
            captured["kwargs"] = kwargs
            self.stdin = io.BytesIO()
            self.stdout = io.BytesIO(b"hello")
            self.stderr = io.BytesIO(b"")
            self.returncode = 0
        def wait(self, timeout=None): return self.returncode
    monkeypatch.setattr(sandbox.subprocess, "Popen", FakeProcess)
    result = sandbox.run_python([{"name": "main.py", "content": "print('hello')"}])
    command = captured["command"]
    assert "--network=none" in command and "--read-only" in command
    assert "--cap-drop=ALL" in command and "--pids-limit=48" in command
    assert "--user=65534:65534" in command
    assert result["status"] == "passed" and result["host_fallback"] is False

def test_missing_docker_never_falls_back_to_host(monkeypatch):
    from fastapi import HTTPException
    import app.sandbox as sandbox
    monkeypatch.setattr(sandbox.shutil, "which", lambda _: None)
    with pytest.raises(sandbox.SandboxUnavailable):
        sandbox.run_python([{"name": "main.py", "content": "print('unsafe')"}])


def test_c_sandbox_compiles_and_runs_only_inside_restricted_docker(monkeypatch):
    import io
    import app.sandbox as sandbox
    captured = {}
    monkeypatch.setattr(sandbox.shutil, "which", lambda _: "/usr/bin/docker")
    class FakeProcess:
        def __init__(self, command, **kwargs):
            captured["command"] = command
            self.stdin = io.BytesIO(); self.stdout = io.BytesIO(b"3\\n"); self.stderr = io.BytesIO(); self.returncode = 0
        def wait(self, timeout=None): return self.returncode
    monkeypatch.setattr(sandbox.subprocess, "Popen", FakeProcess)
    result = sandbox.run_c([{"name":"main.c","content":"int main(void){return 0;}"}], stdin="1 2")
    command = captured["command"]
    assert "gcc:13.5.0-bookworm" in command and "--network=none" in command and "--read-only" in command
    assert "--cap-drop=ALL" in command and "--pids-limit=48" in command
    assert "gcc -std=c17" in command[-1]
    assert result["status"] == "passed" and result["host_fallback"] is False


def test_javascript_sandbox_is_networkless_and_restricted(monkeypatch):
    import io
    import app.sandbox as sandbox
    captured = {}
    monkeypatch.setattr(sandbox.shutil, "which", lambda _: "/usr/bin/docker")
    class FakeProcess:
        def __init__(self, command, **kwargs):
            captured["command"] = command
            self.stdin = io.BytesIO(); self.stdout = io.BytesIO(b"ok\\n"); self.stderr = io.BytesIO(); self.returncode = 0
        def wait(self, timeout=None): return self.returncode
    monkeypatch.setattr(sandbox.subprocess, "Popen", FakeProcess)
    result = sandbox.run_javascript([{"name":"main.js","content":"console.log('ok')"}])
    assert "node:22-alpine" in captured["command"]
    assert "--network=none" in captured["command"] and "--read-only" in captured["command"]
    assert result["status"] == "passed" and result["host_fallback"] is False


def test_sql_runner_allows_read_only_select_and_blocks_mutation():
    import json
    from app.sandbox import run_sql
    data = {"customers":[[1,"Asha",1]],"orders":[[1,1,12,"paid"]]}
    allowed = run_sql("SELECT c.name, SUM(o.amount) AS total FROM customers c JOIN orders o ON o.customer_id=c.id GROUP BY c.name", json.dumps(data))
    assert allowed["status"] == "passed" and '"total":12.0' in allowed["stdout"]
    blocked = run_sql("DELETE FROM customers", json.dumps(data))
    assert blocked["status"] == "failed" and "not authorized" in blocked["stderr"].lower()


def test_sandbox_supports_safe_nested_source_paths(monkeypatch):
    import io
    import app.sandbox as sandbox
    captured = {}
    monkeypatch.setattr(sandbox.shutil, "which", lambda _: "/usr/bin/docker")
    class FakeProcess:
        def __init__(self, command, **kwargs):
            captured["command"] = command
            self.stdin = io.BytesIO(); self.stdout = io.BytesIO(b"nested-ok\n"); self.stderr = io.BytesIO(); self.returncode = 0
        def wait(self, timeout=None): return self.returncode
    monkeypatch.setattr(sandbox.subprocess, "Popen", FakeProcess)
    result = sandbox.run_python([
        {"name":"src/main.py","content":"from helper import value\nprint(value)"},
        {"name":"src/helper.py","content":"value = 'nested-ok'"}
    ], entrypoint="src/main.py")
    assert result["status"] == "passed"
    assert "src/main.py" in captured["command"]


def test_sandbox_rejects_hidden_and_excessively_nested_paths():
    from app.sandbox import run_python, SandboxInputError
    with pytest.raises(SandboxInputError):
        run_python([{"name":"src/.secret.py","content":"print(1)"}], entrypoint="src/.secret.py")
    deep = "a/b/c/d/e/f/g/main.py"
    with pytest.raises(SandboxInputError):
        run_python([{"name":deep,"content":"print(1)"}], entrypoint=deep)


def test_c_sandbox_links_all_safe_source_files_and_headers(monkeypatch):
    import io
    import app.sandbox as sandbox
    captured={}
    monkeypatch.setattr(sandbox.shutil,"which",lambda _:"/usr/bin/docker")
    class FakeProcess:
        def __init__(self,command,**kwargs):
            captured["command"]=command;self.stdin=io.BytesIO();self.stdout=io.BytesIO(b"multi-file\n");self.stderr=io.BytesIO();self.returncode=0
        def wait(self,timeout=None): return self.returncode
    monkeypatch.setattr(sandbox.subprocess,"Popen",FakeProcess)
    result=sandbox.run_c([
        {"name":"src/main.c","content":"#include \"helper.h\"\nint main(){return value();}"},
        {"name":"src/helper.c","content":"#include \"helper.h\"\nint value(){return 0;}"},
        {"name":"src/helper.h","content":"int value(void);"}
    ],entrypoint="src/main.c")
    command=" ".join(captured["command"])
    assert result["status"]=="passed"
    assert "/workspace/src/main.c" in command and "/workspace/src/helper.c" in command
    assert "/workspace/src/helper.h" not in command


def test_python_sandbox_timeout_kills_container_and_docker_client(monkeypatch):
    import io
    import subprocess
    import app.sandbox as sandbox

    captured = {"killed": False, "container_kill": None}
    monkeypatch.setattr(sandbox.shutil, "which", lambda _: "/usr/bin/docker")

    class TimedOutProcess:
        def __init__(self, command, **kwargs):
            self.stdin = io.BytesIO()
            self.stdout = io.BytesIO()
            self.stderr = io.BytesIO()
            self.returncode = -9
            cidfile = command[command.index("--cidfile") + 1]
            with open(cidfile, "w", encoding="utf-8") as handle:
                handle.write("container-123")
            self.wait_calls = 0

        def wait(self, timeout=None):
            self.wait_calls += 1
            if self.wait_calls == 1:
                raise subprocess.TimeoutExpired("docker run", timeout)
            return self.returncode

        def kill(self):
            captured["killed"] = True

    monkeypatch.setattr(sandbox.subprocess, "Popen", TimedOutProcess)
    def fake_run(command, **kwargs):
        captured["container_kill"] = command
        return type("Result", (), {"returncode": 0})()
    monkeypatch.setattr(sandbox.subprocess, "run", fake_run)

    result = sandbox.run_python([{"name": "main.py", "content": "while True: pass"}], timeout=1)
    assert result["status"] == "timeout"
    assert result["timed_out"] is True
    assert captured["killed"] is True
    assert captured["container_kill"] == ["/usr/bin/docker", "kill", "container-123"]
    assert result["host_fallback"] is False


def test_missing_sandbox_image_is_reported_without_host_fallback(monkeypatch):
    import io
    import app.sandbox as sandbox

    monkeypatch.setattr(sandbox.shutil, "which", lambda _: "/usr/bin/docker")

    class MissingImageProcess:
        def __init__(self, command, **kwargs):
            self.stdin = io.BytesIO()
            self.stdout = io.BytesIO()
            self.stderr = io.BytesIO(b"Unable to find image locally")
            self.returncode = 125

        def wait(self, timeout=None):
            return self.returncode

    monkeypatch.setattr(sandbox.subprocess, "Popen", MissingImageProcess)
    result = sandbox.run_python([{"name": "main.py", "content": "print('unsafe fallback')"}])
    assert result["status"] == "runner_error"
    assert "Unable to find image locally" in result["stderr"]
    assert result["host_fallback"] is False
