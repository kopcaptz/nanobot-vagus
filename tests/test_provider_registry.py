from __future__ import annotations

import os


def test_find_gateway_by_provider_name() -> None:
    from nanobot.providers.registry import find_gateway

    spec = find_gateway(provider_name="vllm")
    assert spec is not None
    assert spec.name == "vllm"
    assert spec.is_local is True


def test_find_gateway_by_api_key_prefix() -> None:
    from nanobot.providers.registry import find_gateway

    spec = find_gateway(api_key="sk-or-123")
    assert spec is not None
    assert spec.name == "openrouter"
    assert spec.is_gateway is True


def test_find_gateway_by_api_base_keyword() -> None:
    from nanobot.providers.registry import find_gateway

    spec = find_gateway(api_base="https://aihubmix.com/v1")
    assert spec is not None
    assert spec.name == "aihubmix"
    assert spec.is_gateway is True


def test_litellm_provider_resolve_model_gateway_openrouter(monkeypatch) -> None:
    # Ensure env changes performed by the provider are cleaned up afterwards
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    from nanobot.providers.litellm_provider import LiteLLMProvider

    p = LiteLLMProvider(
        api_key="sk-or-123",
        provider_name="openrouter",
        default_model="anthropic/claude-opus-4-5",
    )

    assert p._resolve_model("anthropic/claude-opus-4-5") == "openrouter/anthropic/claude-opus-4-5"
    assert p._resolve_model("openrouter/anthropic/claude-opus-4-5") == "openrouter/anthropic/claude-opus-4-5"

    # Gateway mode should override (set) env var
    assert os.environ.get("OPENROUTER_API_KEY") == "sk-or-123"


def test_litellm_provider_resolve_model_gateway_aihubmix_strips_prefix(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    from nanobot.providers.litellm_provider import LiteLLMProvider

    p = LiteLLMProvider(
        api_key="x",
        provider_name="aihubmix",
        default_model="anthropic/claude-opus-4-5",
    )

    # aihubmix uses OpenAI-compatible prefix and strips the provider/model prefix
    assert p._resolve_model("anthropic/claude-opus-4-5") == "openai/claude-opus-4-5"
    assert os.environ.get("OPENAI_API_KEY") == "x"


def test_litellm_provider_resolve_model_standard_prefixing() -> None:
    from nanobot.providers.litellm_provider import LiteLLMProvider

    p = LiteLLMProvider(
        api_key=None,
        provider_name=None,
        default_model="deepseek-chat",
    )

    assert p._resolve_model("deepseek-chat") == "deepseek/deepseek-chat"
    # Do not double-prefix when already routed
    assert p._resolve_model("deepseek/deepseek-chat") == "deepseek/deepseek-chat"

