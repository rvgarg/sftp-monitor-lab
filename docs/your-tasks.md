# Your two tasks

## 1. Retry logic (`monitor/monitor.py`)

`is_permanent(message)` gets the stderr text of a failed `sftp` run. Return True when
retrying cannot help (wrong key, wrong host key, no permission). Everything else is temporary.

`send_with_retry(send, attempts, base_delay, sleep)`:
- call `send()`; it raises `SftpError` on failure
- on success, return the number of attempts used
- permanent error: raise `PermanentError` immediately
- temporary error: wait `base_delay`, then double it each time, and try again
- after the last attempt, raise `TransientError` without waiting
- use the `sleep` argument, not `time.sleep`, so tests run instantly

Check: `.venv/bin/pytest tests/test_retry.py`

Think about: what should a full disk on the server count as? Why does the delay double?

## 2. Pipeline (`.github/workflows/ci.yml`)

- Triggers: pull requests, and pushes to `main`.
- Job `test`: Python 3.13, install `requirements-dev.txt`, `ruff check .`, `pytest`,
  then `E2E=1 pytest` (GitHub's Ubuntu runners already have Docker).
- Job `image` (needs `test`): build `./monitor`, scan it with Trivy, fail on HIGH or CRITICAL.
- On `main` only: log in to `ghcr.io` with `GITHUB_TOKEN` and push, tagged with the commit SHA.
- Set `permissions:` to the minimum; only the publishing job needs `packages: write`.
- Pin `actions/checkout` and `aquasecurity/trivy-action` to a full commit SHA.
