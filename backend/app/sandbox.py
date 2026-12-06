"""Docker-isolated Python challenge runner. Never falls back to host execution."""
from __future__ import annotations
import os, re, shutil, subprocess, tempfile, threading
from pathlib import Path
from typing import Any

MAX_FILES = 12
MAX_FILE_BYTES = 64_000
MAX_TOTAL_BYTES = 256_000
MAX_TIMEOUT = 8
MAX_PYTHON_TIMEOUT = 20
MAX_OUTPUT_BYTES = 12_000
ALLOWED_SOURCE_PATH = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$")

def _valid_source_path(value: str, extension: str) -> bool:
    if not isinstance(value, str) or len(value) > 180 or not ALLOWED_SOURCE_PATH.fullmatch(value): return False
    parts = value.split("/")
    return len(parts) <= 6 and all(part not in {".", ".."} and not part.startswith(".") for part in parts) and value.endswith(extension)

class SandboxUnavailable(RuntimeError): pass
class SandboxInputError(ValueError): pass


def _drain(stream, target: bytearray, truncated: list[bool]) -> None:
    """Continuously drain a pipe while retaining only a bounded output prefix."""
    while True:
        chunk = stream.read(4096)
        if not chunk: break
        remaining = MAX_OUTPUT_BYTES - len(target)
        if remaining > 0: target.extend(chunk[:remaining])
        if len(chunk) > remaining: truncated[0] = True


def run_python(files: list[dict[str, str]], entrypoint: str = "main.py", stdin: str = "", timeout: int = 5) -> dict[str, Any]:
    """Run submitted Python in a disposable, networkless, read-only Docker container."""
    if not files or len(files) > MAX_FILES:
        raise SandboxInputError(f"Provide between 1 and {MAX_FILES} source files.")
    if not _valid_source_path(entrypoint, ".py"):
        raise SandboxInputError("Entrypoint must be a safe relative .py path (maximum six directories).")
    normalized: dict[str, str] = {}
    total = 0
    for item in files:
        name, content = item.get("name", ""), item.get("content", "")
        if not _valid_source_path(name, ".py"):
            raise SandboxInputError("Only safe relative Python source paths are accepted.")
        if name in normalized:
            raise SandboxInputError(f"Duplicate filename: {name}")
        size = len(content.encode("utf-8"))
        if size > MAX_FILE_BYTES:
            raise SandboxInputError(f"{name} exceeds the per-file size limit.")
        total += size
        normalized[name] = content
    if total > MAX_TOTAL_BYTES:
        raise SandboxInputError("Submission exceeds the total source size limit.")
    if entrypoint not in normalized:
        raise SandboxInputError("Entrypoint file was not provided.")
    if len(stdin.encode("utf-8")) > 12_000:
        raise SandboxInputError("Standard input exceeds 12 KB.")
    timeout = max(1, min(int(timeout), MAX_PYTHON_TIMEOUT))
    docker = shutil.which("docker")
    if not docker:
        raise SandboxUnavailable("Docker CLI is not installed. No host execution fallback is permitted.")

    import time
    with tempfile.TemporaryDirectory(prefix="companion-sandbox-") as tmp:
        root = Path(tmp); root.chmod(0o755)
        for name, content in normalized.items():
            target = root / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_text(content, encoding="utf-8"); target.chmod(0o444)
        cidfile = root / "container.cid"
        command = [docker, "run", "--rm", "--pull=never", "--cidfile", str(cidfile), "--network=none", "--read-only",
                   "--pids-limit=48", "--memory=128m", "--memory-swap=128m", "--cpus=0.5",
                   "--security-opt=no-new-privileges", "--cap-drop=ALL", "--user=65534:65534",
                   "--tmpfs", "/tmp:rw,noexec,nosuid,size=8m,mode=1777", "--volume", f"{root}:/workspace:ro",
                   "--workdir=/workspace", "python:3.12-alpine", "python", "-I", entrypoint]
        safe_env = {key: os.environ[key] for key in ("PATH", "HOME", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CERT_PATH", "DOCKER_TLS_VERIFY", "DOCKER_CONFIG") if key in os.environ}
        try:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=safe_env)
        except OSError as exc:
            raise SandboxUnavailable(f"Docker could not be started: {type(exc).__name__}")
        stdout, stderr = bytearray(), bytearray()
        stdout_truncated, stderr_truncated = [False], [False]
        readers = [threading.Thread(target=_drain, args=(process.stdout, stdout, stdout_truncated), daemon=True),
                   threading.Thread(target=_drain, args=(process.stderr, stderr, stderr_truncated), daemon=True)]
        for thread in readers: thread.start()
        def send_input():
            try:
                process.stdin.write(stdin.encode("utf-8")); process.stdin.flush()
            except (BrokenPipeError, OSError): pass
            finally:
                try: process.stdin.close()
                except OSError: pass
        writer = threading.Thread(target=send_input, daemon=True); writer.start()
        timed_out = False
        started = time.perf_counter()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                if cidfile.exists():
                    container_id = cidfile.read_text(encoding="utf-8").strip()
                    if container_id: subprocess.run([docker, "kill", container_id], capture_output=True, timeout=2, env=safe_env, check=False)
            except (OSError, subprocess.TimeoutExpired): pass
            process.kill(); process.wait(timeout=2)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        writer.join(timeout=1)
        for thread in readers: thread.join(timeout=2)
        out_text, err_text = stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace")
        code = process.returncode
        status = "timeout" if timed_out else "runner_error" if code == 125 else "passed" if code == 0 else "failed"
        return {"status": status, "exit_code": code, "stdout": out_text, "stderr": err_text,
                "stdout_truncated": stdout_truncated[0], "stderr_truncated": stderr_truncated[0],
                "timed_out": timed_out, "execution_ms": elapsed_ms, "memory_limit_mb": 128, "isolation": "docker-networkless-readonly-resource-limited",
                "host_fallback": False}


def run_c(files: list[dict[str, str]], entrypoint: str = "main.c", stdin: str = "", timeout: int = 5) -> dict[str, Any]:
    """Compile and execute C in a disposable networkless Docker container.

    Compilation and execution occur in the same restricted container. The writable
    executable tmpfs is required for the compiler output; the submitted source mount
    and container root filesystem remain read-only.
    """
    import time
    if not files or len(files) > MAX_FILES:
        raise SandboxInputError(f"Provide between 1 and {MAX_FILES} source files.")
    if not _valid_source_path(entrypoint, ".c"):
        raise SandboxInputError("Entrypoint must be a safe relative .c path (maximum six directories).")
    normalized: dict[str, str] = {}
    total = 0
    for item in files:
        name, content = item.get("name", ""), item.get("content", "")
        if not (_valid_source_path(name, ".c") or _valid_source_path(name, ".h")):
            raise SandboxInputError("Only safe relative C source/header paths are accepted.")
        if name in normalized: raise SandboxInputError(f"Duplicate filename: {name}")
        size = len(content.encode("utf-8"))
        if size > MAX_FILE_BYTES: raise SandboxInputError(f"{name} exceeds the per-file size limit.")
        total += size; normalized[name] = content
    if total > MAX_TOTAL_BYTES: raise SandboxInputError("Submission exceeds the total source size limit.")
    if entrypoint not in normalized: raise SandboxInputError("Entrypoint file was not provided.")
    if len(stdin.encode("utf-8")) > 12_000: raise SandboxInputError("Standard input exceeds 12 KB.")
    timeout = max(1, min(int(timeout), MAX_TIMEOUT))
    docker = shutil.which("docker")
    if not docker: raise SandboxUnavailable("Docker CLI is not installed. No host execution fallback is permitted.")

    with tempfile.TemporaryDirectory(prefix="companion-c-sandbox-") as tmp:
        root = Path(tmp); root.chmod(0o755)
        for name, content in normalized.items():
            target = root / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_text(content, encoding="utf-8"); target.chmod(0o444)
        cidfile = root / "container.cid"
        c_sources=[name for name in normalized if name.endswith(".c")]
        if entrypoint not in c_sources: raise SandboxInputError("C entrypoint must be a .c source file")
        compile_inputs=" ".join(f"/workspace/{name}" for name in c_sources)
        compile_and_run = f"gcc -std=c17 -O2 -pipe -Wall -Wextra -I/workspace {compile_inputs} -o /tmp/solution && /tmp/solution"
        command = [docker, "run", "--rm", "--pull=never", "--cidfile", str(cidfile), "--network=none", "--read-only",
                   "--pids-limit=48", "--memory=192m", "--memory-swap=192m", "--cpus=0.5",
                   "--security-opt=no-new-privileges", "--cap-drop=ALL", "--user=65534:65534",
                   "--tmpfs", "/tmp:rw,exec,nosuid,size=64m,mode=1777", "--volume", f"{root}:/workspace:ro",
                   "--workdir=/workspace", "gcc:13.5.0-bookworm", "sh", "-c", compile_and_run]
        safe_env = {key: os.environ[key] for key in ("PATH", "HOME", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CERT_PATH", "DOCKER_TLS_VERIFY", "DOCKER_CONFIG") if key in os.environ}
        try: process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=safe_env)
        except OSError as exc: raise SandboxUnavailable(f"Docker could not be started: {type(exc).__name__}")
        stdout, stderr = bytearray(), bytearray()
        out_truncated, err_truncated = [False], [False]
        readers = [threading.Thread(target=_drain, args=(process.stdout, stdout, out_truncated), daemon=True), threading.Thread(target=_drain, args=(process.stderr, stderr, err_truncated), daemon=True)]
        for thread in readers: thread.start()
        def send_input():
            try: process.stdin.write(stdin.encode("utf-8")); process.stdin.flush()
            except (BrokenPipeError, OSError): pass
            finally:
                try: process.stdin.close()
                except OSError: pass
        writer = threading.Thread(target=send_input, daemon=True); writer.start()
        started = time.perf_counter(); timed_out = False
        try: process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                if cidfile.exists():
                    container_id = cidfile.read_text(encoding="utf-8").strip()
                    if container_id: subprocess.run([docker, "kill", container_id], capture_output=True, timeout=2, env=safe_env, check=False)
            except (OSError, subprocess.TimeoutExpired): pass
            process.kill(); process.wait(timeout=2)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        writer.join(timeout=1)
        for thread in readers: thread.join(timeout=2)
        out_text, err_text = stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace")
        code = process.returncode
        if timed_out: status = "timeout"
        elif code == 125: status = "runner_error"
        elif code == 0: status = "passed"
        elif "error:" in err_text or "fatal error:" in err_text: status = "compile_error"
        else: status = "failed"
        return {"status": status, "exit_code": code, "stdout": out_text, "stderr": err_text,
                "stdout_truncated": out_truncated[0], "stderr_truncated": err_truncated[0], "timed_out": timed_out,
                "execution_ms": elapsed_ms, "memory_limit_mb": 192, "isolation": "docker-networkless-readonly-resource-limited", "host_fallback": False}


def run_javascript(files: list[dict[str, str]], entrypoint: str = "main.js", stdin: str = "", timeout: int = 5) -> dict[str, Any]:
    """Execute JavaScript using Node.js in a restricted, networkless container."""
    import time
    if not files or len(files) > MAX_FILES: raise SandboxInputError(f"Provide between 1 and {MAX_FILES} source files.")
    if not _valid_source_path(entrypoint, ".js"): raise SandboxInputError("Entrypoint must be a safe relative .js path (maximum six directories).")
    normalized: dict[str, str] = {}; total = 0
    for item in files:
        name, content = item.get("name", ""), item.get("content", "")
        if not _valid_source_path(name, ".js"): raise SandboxInputError("Only safe relative JavaScript source paths are accepted.")
        if name in normalized: raise SandboxInputError(f"Duplicate filename: {name}")
        size = len(content.encode("utf-8"))
        if size > MAX_FILE_BYTES: raise SandboxInputError(f"{name} exceeds the per-file size limit.")
        total += size; normalized[name] = content
    if total > MAX_TOTAL_BYTES: raise SandboxInputError("Submission exceeds the total source size limit.")
    if entrypoint not in normalized: raise SandboxInputError("Entrypoint file was not provided.")
    if len(stdin.encode("utf-8")) > 12_000: raise SandboxInputError("Standard input exceeds 12 KB.")
    timeout = max(1, min(int(timeout), MAX_TIMEOUT)); docker = shutil.which("docker")
    if not docker: raise SandboxUnavailable("Docker CLI is not installed. No host execution fallback is permitted.")
    with tempfile.TemporaryDirectory(prefix="companion-js-sandbox-") as tmp:
        root = Path(tmp); root.chmod(0o755)
        for name, content in normalized.items():
            target = root / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_text(content, encoding="utf-8"); target.chmod(0o444)
        cidfile = root / "container.cid"
        command = [docker, "run", "--rm", "--pull=never", "--cidfile", str(cidfile), "--network=none", "--read-only", "--pids-limit=48", "--memory=128m", "--memory-swap=128m", "--cpus=0.5", "--security-opt=no-new-privileges", "--cap-drop=ALL", "--user=65534:65534", "--tmpfs", "/tmp:rw,noexec,nosuid,size=8m,mode=1777", "--volume", f"{root}:/workspace:ro", "--workdir=/workspace", "node:22-alpine", "node", "--max-old-space-size=64", entrypoint]
        safe_env = {key: os.environ[key] for key in ("PATH", "HOME", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CERT_PATH", "DOCKER_TLS_VERIFY", "DOCKER_CONFIG") if key in os.environ}
        try: process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=safe_env)
        except OSError as exc: raise SandboxUnavailable(f"Docker could not be started: {type(exc).__name__}")
        stdout, stderr = bytearray(), bytearray(); out_truncated, err_truncated = [False], [False]
        readers = [threading.Thread(target=_drain, args=(process.stdout, stdout, out_truncated), daemon=True), threading.Thread(target=_drain, args=(process.stderr, stderr, err_truncated), daemon=True)]
        for thread in readers: thread.start()
        def send_input():
            try: process.stdin.write(stdin.encode("utf-8")); process.stdin.flush()
            except (BrokenPipeError, OSError): pass
            finally:
                try: process.stdin.close()
                except OSError: pass
        writer = threading.Thread(target=send_input, daemon=True); writer.start()
        started = time.perf_counter(); timed_out = False
        try: process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                if cidfile.exists():
                    container_id = cidfile.read_text(encoding="utf-8").strip()
                    if container_id: subprocess.run([docker, "kill", container_id], capture_output=True, timeout=2, env=safe_env, check=False)
            except (OSError, subprocess.TimeoutExpired): pass
            process.kill(); process.wait(timeout=2)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2); writer.join(timeout=1)
        for thread in readers: thread.join(timeout=2)
        out_text, err_text = stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace"); code = process.returncode
        status = "timeout" if timed_out else "runner_error" if code == 125 else "passed" if code == 0 else "failed"
        return {"status": status, "exit_code": code, "stdout": out_text, "stderr": err_text, "stdout_truncated": out_truncated[0], "stderr_truncated": err_truncated[0], "timed_out": timed_out, "execution_ms": elapsed_ms, "memory_limit_mb": 128, "isolation": "docker-networkless-readonly-resource-limited", "host_fallback": False}


def run_sql(query: str, stdin: str = "", timeout_ms: int = 150) -> dict[str, Any]:
    """Execute a read-only SQLite SELECT against an in-memory challenge dataset.

    No database file, extension loading, DDL, DML, attach, pragma or filesystem access
    is available to the submitted SQL. A VM instruction/time budget aborts runaway queries.
    """
    import json
    import sqlite3
    import time
    if len(query.encode("utf-8")) > 16_000: raise SandboxInputError("SQL submission exceeds 16 KB.")
    if len(stdin.encode("utf-8")) > 12_000: raise SandboxInputError("SQL challenge dataset exceeds 12 KB.")
    try: data = json.loads(stdin or "{}")
    except json.JSONDecodeError as exc: raise SandboxInputError("SQL challenge dataset must be valid JSON.") from exc
    if not isinstance(data, dict): raise SandboxInputError("SQL dataset must be a JSON object.")
    connection = sqlite3.connect(":memory:")
    connection.enable_load_extension(False)
    try:
        if "customers" in data:
            customers=data["customers"]
            if not isinstance(customers,list) or len(customers)>500 or any(not isinstance(r,list) or len(r)!=3 or not isinstance(r[1],str) or len(r[1])>200 for r in customers):
                raise SandboxInputError("customers must contain at most 500 [id,name,active] rows")
            connection.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, active INTEGER NOT NULL)")
            connection.executemany("INSERT INTO customers(id,name,active) VALUES(?,?,?)", customers)
        if "orders" in data:
            orders=data["orders"]
            if not isinstance(orders,list) or len(orders)>1000 or any(not isinstance(r,list) or len(r)!=4 or not isinstance(r[3],str) or len(r[3])>40 for r in orders):
                raise SandboxInputError("orders must contain at most 1,000 [id,customer_id,amount,status] rows")
            connection.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, amount REAL NOT NULL, status TEXT NOT NULL)")
            connection.executemany("INSERT INTO orders(id,customer_id,amount,status) VALUES(?,?,?,?)", orders)
        started = time.perf_counter(); steps = [0]; deadline = started + min(max(timeout_ms, 10), 500) / 1000
        def progress():
            steps[0] += 1000
            return 1 if time.perf_counter() > deadline or steps[0] > 1_000_000 else 0
        connection.set_progress_handler(progress, 1000)
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, getattr(sqlite3,"SQLITE_RECURSIVE", 33)}
        allowed_functions = {"sum","avg","count","min","max","lower","upper","length","substr","coalesce","ifnull","round","abs","typeof","trim","ltrim","rtrim","replace","printf","group_concat","unicode","hex","quote","nullif","instr"}
        def authorizer(action, arg1, arg2, database, trigger):
            if action == sqlite3.SQLITE_FUNCTION and str(arg2 or arg1 or "").lower() not in allowed_functions:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY
        connection.set_authorizer(authorizer)
        cursor = connection.execute(query)
        if cursor.description is None: raise SandboxInputError("Only read-only SELECT queries are allowed.")
        columns = [item[0] for item in cursor.description]
        result_rows = cursor.fetchmany(501)
        if len(result_rows) > 500: raise SandboxInputError("Query returned more than 500 rows.")
        output = json.dumps([dict(zip(columns,row)) for row in result_rows], ensure_ascii=False, default=str, separators=(",",":"))
        elapsed = round((time.perf_counter()-started)*1000,2)
        return {"status":"passed","exit_code":0,"stdout":output+"\n","stderr":"","execution_ms":elapsed,"memory_limit_mb":16,"isolation":"sqlite-in-memory-readonly-authorizer-progress-budget","host_fallback":False}
    except SandboxInputError:
        raise
    except (sqlite3.DatabaseError, TypeError, ValueError, OverflowError) as exc:
        return {"status":"failed","exit_code":1,"stdout":"","stderr":str(exc)[:3000],"execution_ms":round((time.perf_counter()-started)*1000,2) if 'started' in locals() else 0,"memory_limit_mb":16,"isolation":"sqlite-in-memory-readonly-authorizer-progress-budget","host_fallback":False}
    finally:
        connection.close()
