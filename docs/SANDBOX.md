# Engineering Lab — Python Sandbox

The `POST /api/v1/engineering/run-python` endpoint accepts a small set of `.py` files and runs the selected entrypoint in a disposable Docker container.

## Runtime requirements

1. Install Docker Engine/Desktop and ensure the backend process can access the Docker daemon.
2. Pull the runtime image once: `docker pull python:3.12-alpine`.
3. Start the backend. The runner uses `--pull=never`, so challenge execution does not trigger an implicit image download.

## Request

```json
{
  "files": [{"name": "main.py", "content": "print(input())"}],
  "entrypoint": "main.py",
  "stdin": "hello",
  "timeout_seconds": 5
}
```

Limits: 12 files, 64 KB per file, 256 KB total source, simple filenames only, `.py` files only, and 1–8 seconds runtime. The container has no network, a read-only source mount, non-root UID, dropped capabilities, no-new-privileges, 128 MB memory, half a CPU, and a process cap. Output is truncated to 12 KB per stream.

The response identifies the isolation mode and explicitly reports `host_fallback: false`. Missing Docker returns HTTP 503. Invalid paths/files return HTTP 422. A Docker daemon/image failure is surfaced as a runner error. Do not expose this development runner to untrusted public users without a dedicated isolated worker environment and stronger VM/runtime isolation.

## Automated challenge assessment

The Engineering Lab exposes five server-defined Python challenges through `GET /api/v1/engineering/challenges`. Public challenge metadata includes the prompt, starter code and test count, but omits test inputs and expected outputs. `POST /api/v1/engineering/challenges/{challenge_id}/assess` executes each server-side test case in a fresh Docker sandbox using the same no-network/read-only/resource-limited runner, compares normalized stdout, records per-case outcomes and persists an assessment resource. The endpoint returns actual output for failed cases but never returns hidden expected output or test input. Scores measure only the challenge test suite, not general code quality or security.

The UI provides a challenge selector, starter code editor, submit action, score and per-case feedback. Docker must be available; the endpoint never falls back to host Python.

## Multi-language Engineering Arena runners

The separate `/api/v1/engineering-arena` engine supports C, Python, JavaScript and SQL challenges. Pull these images before first execution:

```bash
docker pull gcc:13.5.0-bookworm
docker pull node:22-alpine
```

C compiles and runs in the same restricted `gcc:13.5.0-bookworm` container. Python runs in `python:3.12-alpine`. JavaScript runs in `node:22-alpine`. All three use `--network=none`, read-only source/root filesystems, non-root UID, dropped capabilities, no-new-privileges, bounded output, process/memory/CPU caps and short timeouts. C uses a restricted executable tmpfs only for the compiler output. There is no host fallback. Wall time includes compilation for C; memory is limited but not measured as peak usage.

The SQL challenge runs in an in-memory SQLite connection with a read-only authorizer, SQL function allowlist, progress handler, row cap and disabled extension loading. It does not access database files.

The challenge bank keeps hidden tests server-side. Submissions are persisted with test outcomes, and one-time XP/achievements are awarded only after all configured tests pass. Scores represent test-suite correctness, not professional certification. See `docs/ENGINEERING_ARENA.md`.


## Live Docker verification in CI

The CI workflow pulls the pinned Python, GCC and Node runner images and runs `tests/test_sandbox_live.py` with `COMPANION_RUN_LIVE_SANDBOX_TESTS=1`. These tests exercise actual Python/C/JavaScript containers, verify non-root UID, read-only submitted source and disabled network for Python, and confirm compiler/runtime output. The same tests are skipped in the ordinary unit suite unless explicitly enabled.

This CI runtime check supplements mocked command-construction tests. It does not replace target-machine validation of daemon configuration, CPU/memory/process enforcement, timeout cleanup, image provenance or the production worker isolation boundary.
