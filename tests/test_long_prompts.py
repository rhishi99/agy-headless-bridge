"""Prompts too long for a command line reach agy through a temp file."""

import os
import re
import sys

import pytest

from agy_headless_bridge import bridge

LONG = "first line\n" + "नमस्ते \"quoted\" x\n" * 8000 + "LAST LINE"


def _capture(monkeypatch, error=None):
    seen = {}

    def fake(argv, *args, **kwargs):
        seen["argv"] = argv
        seen["prompt"] = argv[argv.index("-p") + 1]
        match = re.search(r'"([^"]+prompt\.md)"', seen["prompt"])
        if match:
            seen["path"] = match[1]
            with open(match[1], encoding="utf-8", newline="") as file:
                seen["content"] = file.read()
        if error:
            raise error
        return "ok", 0

    monkeypatch.setattr(bridge, "_run_direct", fake)
    monkeypatch.setenv(bridge.MODE_ENV, "direct")
    return seen


def test_long_prompt_goes_through_an_attached_file_that_is_removed(monkeypatch):
    seen = _capture(monkeypatch)
    assert bridge.run(LONG, agy_path="fixture-agy", add_dirs=["repo"]) == "ok"
    assert seen["content"] == LONG
    dirs = [seen["argv"][i + 1] for i, arg in enumerate(seen["argv"]) if arg == "--add-dir"]
    assert dirs[0] == "repo"
    assert dirs[1].replace("\\", "/") == os.path.dirname(seen["path"])
    assert len(seen["prompt"]) < 1000
    assert not os.path.exists(seen["path"])


def test_long_prompt_file_is_removed_after_a_timeout(monkeypatch):
    seen = _capture(monkeypatch, bridge.AgyTimeoutError("slow"))
    with pytest.raises(bridge.AgyTimeoutError):
        bridge.run(LONG, agy_path="fixture-agy")
    assert seen["path"] and not os.path.exists(seen["path"])


def test_short_prompt_stays_on_the_command_line(monkeypatch):
    seen = _capture(monkeypatch)
    bridge.run("hello", agy_path="fixture-agy")
    assert seen["prompt"] == "hello" and "--add-dir" not in seen["argv"]


def test_quotes_count_toward_the_windows_limit(monkeypatch):
    monkeypatch.setattr(bridge.sys, "platform", "win32")
    assert not bridge._needs_prompt_file("x" * 20000)
    assert bridge._needs_prompt_file('"' * 20000)  # each is escaped to two characters
    assert bridge._needs_prompt_file("😀" * 13000)  # two UTF-16 units each


def test_long_prompt_with_heartbeat_keeps_both(monkeypatch):
    seen = _capture(monkeypatch)
    bridge.run(LONG, agy_path="fixture-agy", heartbeat=True)
    assert seen["content"].startswith(LONG) and "progress.log" in seen["content"]


def test_guarded_long_prompt_is_refused_clearly(monkeypatch):
    _capture(monkeypatch)
    monkeypatch.setattr(bridge, "guarded_command", lambda *a: (["guard"], []))
    with pytest.raises(ValueError, match="too long"):
        bridge.run(LONG, agy_path="fixture-agy", allowed_roots=["x"])


@pytest.mark.parametrize("mode", ["direct", "pty"])
def test_long_prompt_really_spawns(monkeypatch, tmp_path, mode):
    """Real process, real OS limit: the stub answers with the file's last line."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(bridge.MODE_ENV, mode)
    real = bridge.build_argv
    (tmp_path / "stub.py").write_text(
        "import re, sys\n"
        "path = re.search(r'\"([^\"]+prompt\\.md)\"', sys.argv[-1])[1]\n"
        "print(open(path, encoding='utf-8').read().splitlines()[-1])\n", encoding="utf-8")
    monkeypatch.setattr(bridge, "build_argv", lambda path, *a, **k: [
        sys.executable, "stub.py", *real(path, *a, **k)[1:]])
    assert "LAST LINE" in bridge.run(LONG, agy_path=sys.executable, timeout=60)
