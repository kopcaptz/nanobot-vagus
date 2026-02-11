from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolate_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """
    Prevent tests from reading/writing the real user home directory.

    nanobot stores config/sessions under ~/.nanobot by default, so we set HOME
    to a per-test temporary directory.
    """
    home = tmp_path / "home"
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    # Some libs may consult USERPROFILE on Windows; harmless on Linux.
    monkeypatch.setenv("USERPROFILE", str(home))
    return home

