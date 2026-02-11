from __future__ import annotations

import json
from pathlib import Path


def test_convert_keys_camel_to_snake_nested() -> None:
    from nanobot.config.loader import convert_keys

    raw = {
        "tools": {"restrictToWorkspace": True, "exec": {"timeout": 12}},
        "channels": {"telegram": {"allowFrom": ["123"]}},
    }
    converted = convert_keys(raw)

    assert converted["tools"]["restrict_to_workspace"] is True
    assert converted["tools"]["exec"]["timeout"] == 12
    assert converted["channels"]["telegram"]["allow_from"] == ["123"]


def test_convert_to_camel_snake_to_camel_nested() -> None:
    from nanobot.config.loader import convert_to_camel

    raw = {
        "tools": {"restrict_to_workspace": True, "exec": {"timeout": 12}},
        "channels": {"telegram": {"allow_from": ["123"]}},
    }
    converted = convert_to_camel(raw)

    assert converted["tools"]["restrictToWorkspace"] is True
    assert converted["tools"]["exec"]["timeout"] == 12
    assert converted["channels"]["telegram"]["allowFrom"] == ["123"]


def test_migrate_config_moves_exec_restrict_to_workspace() -> None:
    from nanobot.config.loader import _migrate_config

    raw = {"tools": {"exec": {"restrictToWorkspace": True}}}
    migrated = _migrate_config(raw)

    assert migrated["tools"]["restrictToWorkspace"] is True
    assert "restrictToWorkspace" not in migrated["tools"]["exec"]


def test_save_config_writes_camel_case(tmp_path: Path) -> None:
    from nanobot.config.loader import save_config
    from nanobot.config.schema import Config

    config = Config()
    config.tools.restrict_to_workspace = True
    config.tools.exec.timeout = 7

    path = tmp_path / "config.json"
    save_config(config, config_path=path)

    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["tools"]["restrictToWorkspace"] is True
    assert data["tools"]["exec"]["timeout"] == 7
    # Ensure snake_case keys are not present in persisted JSON
    assert "restrict_to_workspace" not in data["tools"]


def test_load_config_reads_camel_case_and_applies_migration(tmp_path: Path) -> None:
    from nanobot.config.loader import load_config

    raw = {
        "tools": {
            "exec": {"timeout": 9, "restrictToWorkspace": True},
        },
        "agents": {"defaults": {"workspace": str(tmp_path / "ws")}},
    }

    path = tmp_path / "config.json"
    path.write_text(json.dumps(raw), encoding="utf-8")

    config = load_config(config_path=path)
    assert config.tools.exec.timeout == 9
    # migrated from tools.exec.restrictToWorkspace
    assert config.tools.restrict_to_workspace is True

