from __future__ import annotations

from pathlib import Path


async def test_write_file_allows_paths_inside_allowed_dir(tmp_path: Path) -> None:
    from nanobot.agent.tools.filesystem import WriteFileTool

    allowed = tmp_path / "ws"
    allowed.mkdir()

    target = allowed / "ok.txt"
    tool = WriteFileTool(allowed_dir=allowed)

    result = await tool.execute(path=str(target), content="hello")
    assert "Successfully wrote" in result
    assert target.read_text(encoding="utf-8") == "hello"


async def test_write_file_denies_paths_outside_allowed_dir_even_with_prefix_bypass(tmp_path: Path) -> None:
    """
    Regression test: a string-prefix check can be bypassed:
      allowed=/tmp/ws, target=/tmp/ws2/evil.txt  (starts with "/tmp/ws")
    """
    from nanobot.agent.tools.filesystem import WriteFileTool

    allowed = tmp_path / "ws"
    allowed.mkdir()
    outside_prefix = tmp_path / "ws2"
    outside_prefix.mkdir()

    target = outside_prefix / "evil.txt"
    tool = WriteFileTool(allowed_dir=allowed)

    result = await tool.execute(path=str(target), content="nope")
    assert result.startswith("Error:")
    assert "outside allowed directory" in result
    assert not target.exists()


async def test_write_file_denies_path_traversal_outside_allowed_dir(tmp_path: Path) -> None:
    from nanobot.agent.tools.filesystem import WriteFileTool

    allowed = tmp_path / "ws"
    allowed.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()

    # Even if the path starts inside allowed/, the resolved path escapes it.
    target = allowed / ".." / "outside" / "pwn.txt"
    tool = WriteFileTool(allowed_dir=allowed)

    result = await tool.execute(path=str(target), content="nope")
    assert result.startswith("Error:")
    assert "outside allowed directory" in result
    assert not (outside / "pwn.txt").exists()

