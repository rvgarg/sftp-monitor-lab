"""The liveness probe reads the heartbeat file, so it must stay fresh while retrying."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "monitor"))
import monitor


def test_beats_before_every_attempt(tmp_path, monkeypatch):
    events = []
    failures = ["Connection refused", "Connection refused"]

    def upload(path, cfg):
        events.append("upload")
        if failures:
            raise monitor.SftpError(failures.pop())

    monkeypatch.setattr(monitor, "upload", upload)
    monkeypatch.setattr(monitor, "beat", lambda: events.append("beat"))
    path = tmp_path / "a.csv"
    path.write_text("x")

    monitor.process(path, {"data": tmp_path, "attempts": 3, "base_delay": 0})

    assert events == ["beat", "upload"] * 3


def test_beat_touches_the_file(tmp_path, monkeypatch):
    target = tmp_path / "heartbeat"
    monkeypatch.setattr(monitor, "HEARTBEAT", target)

    monitor.beat()

    assert target.exists()
