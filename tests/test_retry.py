"""Unit tests for the two functions you write. They fail until you implement them."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "monitor"))
import monitor


def failing(*messages):
    """A send() that raises each message in turn, then succeeds."""
    queue = list(messages)

    def send():
        if queue:
            raise monitor.SftpError(queue.pop(0))

    return send


@pytest.mark.parametrize("message", [
    "xfer@sftp: Permission denied (publickey).",
    "Host key verification failed.\r\nConnection closed",
    'dest open "/inbox/a.csv.part": Permission denied',
])
def test_permanent_errors(message):
    assert monitor.is_permanent(message)


@pytest.mark.parametrize("message", [
    "ssh: connect to host sftp port 22: Connection refused",
    "ssh: Could not resolve hostname sftp: Name does not resolve",
    "timed out",
    "size mismatch after upload",
    "Connection closed",
])
def test_temporary_errors(message):
    assert not monitor.is_permanent(message)


def test_first_attempt_works():
    waits = []
    assert monitor.send_with_retry(failing(), sleep=waits.append) == 1
    assert waits == []


def test_backs_off_then_succeeds():
    waits = []
    send = failing("Connection refused", "Connection refused")
    assert monitor.send_with_retry(send, attempts=4, base_delay=1.0, sleep=waits.append) == 3
    assert waits == [1.0, 2.0]


def test_permanent_error_stops_at_once():
    waits = []
    with pytest.raises(monitor.PermanentError):
        monitor.send_with_retry(failing("Permission denied (publickey)."), sleep=waits.append)
    assert waits == []


def test_gives_up_without_a_final_wait():
    waits = []
    with pytest.raises(monitor.TransientError):
        monitor.send_with_retry(failing(*["timed out"] * 9), attempts=3, sleep=waits.append)
    assert waits == [1.0, 2.0]
