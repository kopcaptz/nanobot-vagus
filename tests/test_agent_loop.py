from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from nanobot.bus.queue import MessageBus
from nanobot.providers.base import LLMProvider, LLMResponse, ToolCallRequest


@dataclass
class _ChatCall:
    response: LLMResponse


class _FakeProvider(LLMProvider):
    def __init__(self, scripted: list[_ChatCall]):
        super().__init__(api_key=None, api_base=None)
        self._scripted = list(scripted)

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> LLMResponse:
        if not self._scripted:
            raise AssertionError("FakeProvider: no more scripted responses")
        return self._scripted.pop(0).response

    def get_default_model(self) -> str:
        return "fake/model"


@pytest.mark.asyncio
async def test_agent_loop_executes_tool_calls_and_writes_session_by_session_key(tmp_path: Path) -> None:
    from nanobot.agent.loop import AgentLoop

    workspace = tmp_path / "ws"
    workspace.mkdir()

    target = workspace / "hello.txt"

    provider = _FakeProvider(
        scripted=[
            _ChatCall(
                response=LLMResponse(
                    content="",
                    tool_calls=[
                        ToolCallRequest(
                            id="1",
                            name="write_file",
                            arguments={"path": str(target), "content": "hi"},
                        )
                    ],
                )
            ),
            _ChatCall(response=LLMResponse(content="done")),
        ]
    )

    agent = AgentLoop(
        bus=MessageBus(),
        provider=provider,
        workspace=workspace,
        restrict_to_workspace=True,
        max_iterations=5,
    )

    # Session 1
    out1 = await agent.process_direct("write something", session_key="cli:one", channel="cli", chat_id="direct")
    assert out1 == "done"
    assert target.read_text(encoding="utf-8") == "hi"

    # Session 2 (different session key)
    provider2 = _FakeProvider(scripted=[_ChatCall(response=LLMResponse(content="ok"))])
    agent2 = AgentLoop(bus=MessageBus(), provider=provider2, workspace=workspace, restrict_to_workspace=True)
    out2 = await agent2.process_direct("hello", session_key="cli:two", channel="cli", chat_id="direct")
    assert out2 == "ok"

    # Verify sessions were stored separately under ~/.nanobot/sessions
    sessions_dir = Path.home() / ".nanobot" / "sessions"
    assert (sessions_dir / "cli_one.jsonl").exists()
    assert (sessions_dir / "cli_two.jsonl").exists()

