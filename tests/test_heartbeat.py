from __future__ import annotations


def test_is_heartbeat_empty() -> None:
    from nanobot.heartbeat.service import _is_heartbeat_empty

    assert _is_heartbeat_empty(None) is True
    assert _is_heartbeat_empty("") is True
    assert _is_heartbeat_empty("# Header only\n\n") is True
    assert _is_heartbeat_empty("- [ ]\n# Another header\n") is True

    assert _is_heartbeat_empty("- [ ] Do something\n") is False
    assert _is_heartbeat_empty("Some text\n") is False

