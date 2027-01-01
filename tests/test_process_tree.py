"""A run without a cancel event must not leave agy's children behind on timeout,
and must leave them alone when agy finishes normally."""

import os
import signal
import sys
import time

import pytest

from agy_headless_bridge import bridge

PARENT = """
import subprocess, sys, time
quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# The middle process exits at once, so the worker is an orphan agy no longer parents.
middle = ("import subprocess, sys; subprocess.Popen([sys.executable, 'worker.py'], "
          "stdin=-3, stdout=-3, stderr=-3)")
subprocess.Popen([sys.executable, "worker.py"], **quiet)
subprocess.run([sys.executable, "-c", middle], **quiet)
import pathlib
while len(list(pathlib.Path('.').glob('*.alive'))) < 2:
    time.sleep(0.05)
print("ready", flush=True)
time.sleep(float(sys.argv[1]))
"""
WORKER = """
import os, pathlib, time
mark = pathlib.Path(f"{os.getpid()}.alive")
for _ in range(600):
    mark.write_text(str(time.time()))
    time.sleep(0.1)
"""


def _beating(folder):
    """The workers that still write to their mark."""
    def beats():
        return {mark.name: mark.stat().st_mtime_ns for mark in folder.glob("*.alive")}
    before = beats()
    assert len(before) == 2
    time.sleep(1.5)
    return [name for name, when in beats().items() if when != before[name]]


@pytest.fixture
def workers(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "parent.py").write_text(PARENT, encoding="utf-8")
    (tmp_path / "worker.py").write_text(WORKER, encoding="utf-8")
    yield tmp_path
    for mark in tmp_path.glob("*.alive"):
        try:
            os.kill(int(mark.stem), signal.SIGTERM)
        except OSError:
            pass
    time.sleep(0.3)


RUNNERS = {"direct": lambda *a: bridge._run_direct(*a), "pty": lambda *a: bridge._pty_run(*a)}


@pytest.mark.parametrize("runner", RUNNERS)
@pytest.mark.parametrize("limits", [(60, 6), (6, 60)], ids=["idle", "hard"])
def test_timeout_stops_every_descendant(workers, runner, limits):
    with pytest.raises(bridge.AgyTimeoutError):
        RUNNERS[runner]([sys.executable, "parent.py", "60"], *limits)
    assert _beating(workers) == []


@pytest.mark.parametrize("runner", RUNNERS)
def test_normal_exit_leaves_background_children_alone(workers, runner):
    if runner == "pty" and sys.platform == "win32":
        pytest.skip("closing a ConPTY ends its attached children")
    RUNNERS[runner]([sys.executable, "parent.py", "0"], 60, 60)
    assert len(_beating(workers)) == 2


def test_interrupt_stops_every_descendant(workers, monkeypatch):
    start = time.monotonic()

    def idle(self):
        if time.monotonic() - start > 6:
            raise KeyboardInterrupt
        return 0

    monkeypatch.setattr(bridge._Liveness, "idle", idle)
    with pytest.raises(KeyboardInterrupt):
        bridge._run_direct([sys.executable, "parent.py", "60"], 60)
    assert _beating(workers) == []
