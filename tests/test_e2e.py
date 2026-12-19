"""End-to-end tests against the real SFTP container. Run with: E2E=1 pytest"""

import os
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
DATA = ROOT / "data"
pytestmark = pytest.mark.skipif(not os.environ.get("E2E"), reason="set E2E=1 and start Docker")


def compose(*args):
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def drop(name, text="id,amount\n1,10\n"):
    # write as .part, then rename, so the monitor never sees half a file
    part = DATA / "outbound" / f"{name}.part"
    part.write_text(text)
    part.rename(DATA / "outbound" / name)


def wait_for(path, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if path.exists():
            return
        time.sleep(1)
    pytest.fail(f"{path} did not appear:\n{compose('logs', '--tail', '20', 'monitor')}")


def remote(name):
    return compose("exec", "-T", "sftp", "cat", f"/srv/sftp/inbox/{name}")


@pytest.fixture(scope="module", autouse=True)
def stack():
    subprocess.run([str(ROOT / "scripts/setup.sh")], check=True)
    compose("up", "-d", "--build")
    time.sleep(2)
    yield
    compose("down")


@pytest.fixture
def name(request):
    return f"{request.node.name}-{time.time_ns()}.csv"


def test_delivers(name):
    drop(name)
    wait_for(DATA / "sent" / name)
    assert remote(name) == "id,amount\n1,10\n"


def test_server_down_then_back(name):
    compose("stop", "sftp")
    drop(name)
    time.sleep(4)
    compose("start", "sftp")
    wait_for(DATA / "sent" / name)


def test_permission_denied(name):
    compose("exec", "-T", "sftp", "chmod", "500", "/srv/sftp/inbox")
    try:
        drop(name)
        wait_for(DATA / "failed" / name)
    finally:
        compose("exec", "-T", "sftp", "chmod", "755", "/srv/sftp/inbox")


def test_bad_key(name):
    compose("stop", "monitor")
    drop(name)
    try:
        output = compose("run", "--rm", "-e", "SFTP_KEY=/keys/wrong", "monitor", "python", "/app/monitor.py", "--once")
    finally:
        compose("start", "monitor")
    assert (DATA / "failed" / name).exists()
    assert "PermanentError" in output


def test_partial_file_is_left_alone(name):
    part = DATA / "outbound" / f"{name}.part"
    part.write_text("half a fi")
    time.sleep(5)
    assert part.exists()
    part.unlink()
