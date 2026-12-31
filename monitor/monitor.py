"""Watch data/outbound and deliver each file over SFTP, retrying temporary failures."""

import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

HEARTBEAT = Path(os.environ.get("HEARTBEAT_FILE", "/tmp/heartbeat"))
UNSAFE = set('"\\\n*?[]')  # characters sftp batch mode would interpret


class SftpError(Exception):
    """One failed upload attempt; the message is what sftp wrote to stderr."""


class PermanentError(Exception):
    """Retrying cannot help."""


class TransientError(Exception):
    """Temporary failure that outlived every attempt."""


def log(event, **fields):
    now = datetime.now(UTC).isoformat(timespec="seconds")
    print(json.dumps({"ts": now, "event": event, **fields}), flush=True)


def beat():
    """Tell the liveness probe that the loop is still moving."""
    HEARTBEAT.touch()


def is_permanent(message):
    """YOUR CODE. True if retrying cannot fix this sftp error. See docs/your-tasks.md."""
    text = message.strip()
    if not text:
        return False
    return any(pattern.search(text) for pattern in (
        # Wrong / rejected key or authentication failure
        re.compile(r"permission denied \(.*publickey.*\)", re.IGNORECASE),
        re.compile(r"no mutual signature algorithm", re.IGNORECASE),
        re.compile(r"load key \".*\": (error in libcrypto|invalid format)", re.IGNORECASE),
        # Host key mismatch / MITM warning
        re.compile(r"remote host identification has changed", re.IGNORECASE),
        re.compile(r"host key verification failed", re.IGNORECASE),
        # Remote filesystem / account permission errors
        re.compile(r"permission denied", re.IGNORECASE),
        re.compile(r"no such file or directory", re.IGNORECASE),
        )
    )


def send_with_retry(send, attempts=4, base_delay=1.0, sleep=time.sleep):
    """YOUR CODE. Call send() until it works. See docs/your-tasks.md."""
    delay = base_delay
    for attempt in range(1, attempts + 1):
        try:
            send()
            return attempt
        except SftpError as exc:
            if is_permanent(str(exc)):
                raise PermanentError(f"Failed due to {exc}") from exc
            if attempt == attempts:
                raise TransientError(f"Failed after {attempts} attempts: {exc}") from exc
            sleep(delay)
            delay *= 2


def upload(path, cfg):
    """One attempt: upload as <name>.part, rename, then compare sizes."""
    name = path.name
    batch = f'put "{path}" "inbox/{name}.part"\nrename "inbox/{name}.part" "inbox/{name}"\nls -ln "inbox/{name}"\n'
    command = [
        "sftp", "-b", "-", "-i", cfg["key"], "-P", cfg["port"],
        "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
        "-o", f"UserKnownHostsFile={cfg['known_hosts']}", "-o", "ConnectTimeout=5",
        f"{cfg['user']}@{cfg['host']}",
    ]
    try:
        done = subprocess.run(command, check=False, input=batch, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise SftpError("timed out") from None
    if done.returncode != 0:
        raise SftpError(done.stderr.strip())
    remote = [line.split() for line in done.stdout.splitlines() if line.startswith("-")]
    if not remote or int(remote[-1][4]) != path.stat().st_size:
        raise SftpError("size mismatch after upload")


def process(path, cfg):
    """Deliver one file, then move it to sent/ or failed/."""
    if UNSAFE & set(path.name):
        outcome = "failed"
        log("rejected_name", file=path.name)
    else:
        def attempt():
            beat()
            try:
                upload(path, cfg)
            except SftpError as error:
                log("attempt_failed", file=path.name, error=str(error))
                raise

        try:
            used = send_with_retry(attempt, cfg["attempts"], cfg["base_delay"])
            outcome = "sent"
            log("delivered", file=path.name, attempts=used)
        except (PermanentError, TransientError) as error:
            outcome = "failed"
            log("gave_up", file=path.name, reason=type(error).__name__, error=str(error))
    target = cfg["data"] / outcome
    target.mkdir(exist_ok=True)
    path.rename(target / path.name)


def config():
    env = os.environ.get
    return {
        "host": env("SFTP_HOST", "sftp"),
        "port": env("SFTP_PORT", "22"),
        "user": env("SFTP_USER", "xfer"),
        "key": env("SFTP_KEY", "/keys/client"),
        "known_hosts": env("SFTP_KNOWN_HOSTS", "/keys/known_hosts"),
        "data": Path(env("DATA_DIR", "/data")),
        "attempts": int(env("ATTEMPTS", "6")),
        "base_delay": float(env("BASE_DELAY", "1")),
    }


def run_once(cfg):
    outbound = cfg["data"] / "outbound"
    for path in sorted(outbound.iterdir()):
        # ".part" means the producer is still writing the file
        if path.is_file() and not path.name.startswith(".") and path.suffix != ".part":
            process(path, cfg)


def main():
    cfg = config()
    once = "--once" in sys.argv
    log("started", host=cfg["host"])
    while True:
        beat()
        run_once(cfg)
        if once:
            return
        time.sleep(2)


if __name__ == "__main__":
    main()
