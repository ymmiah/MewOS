"""Launcher smoke: every dock app must open a window, never crash silent.

Runs each app headless (offscreen) as its own process, exactly like a
dock click, and checks it is still alive after startup. Skipped where
PySide6 is not installed; there the apps must show an error window
instead (covered by the wrapper, not here).
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")

DESKTOP = Path(__file__).resolve().parents[1]

APPS = [
    ("AutoMoto", [sys.executable, str(DESKTOP / "automoto.py")]),
    ("Welcome", [sys.executable, str(DESKTOP / "automoto.py"), "--welcome"]),
    ("Mew Files", [sys.executable, str(DESKTOP / "mew_files.py")]),
    ("Trash", [sys.executable, str(DESKTOP / "mew_files.py"), "trash:"]),
    ("Mew Settings", [sys.executable, str(DESKTOP / "mew_settings.py")]),
    ("Coming-soon dialog",
     ["bash", str(DESKTOP / "mewos-coming.sh"), "MewPaw"]),
]


@pytest.mark.parametrize("name,cmd", APPS, ids=[a[0] for a in APPS])
def test_launcher_opens_window(name, cmd, tmp_path):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen",
               HOME=str(tmp_path), XDG_CACHE_HOME=str(tmp_path / ".cache"),
               # mewos-coming.sh calls plain python3 for its dialog
               PATH=str(Path(sys.executable).parent) + os.pathsep
               + os.environ.get("PATH", ""))
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    try:
        time.sleep(3)
        assert proc.poll() is None, (
            f"{name} exited at startup (click would show nothing):\n"
            + (proc.stdout.read() if proc.stdout else ""))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
