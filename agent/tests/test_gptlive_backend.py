"""GPT-Live-Backend: LiveKit Inference (Default) oder direkt OpenAI mit eigenem Key (#30)."""

from __future__ import annotations

import dataclasses

import pytest
from conftest import make_settings

from stepsales_agent.config import DEFAULT_MODELS, ConfigError, load_settings
from stepsales_agent.models import build_llm


def _env(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for key in (
        "STEPSALES_GPTLIVE_BACKEND",
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "LIVEKIT_SIP_OUTBOUND_TRUNK_ID",
        "STEPSALES_TEST_CALLS_ONLY",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("STEPSALES_WEB_TEST", "true")
    for key, value in values.items():
        monkeypatch.setenv(key, value)


def test_default_backend_is_openai_with_gpt_live_1_1(monkeypatch) -> None:
    # #549: GPT-Live 1.1 gibt es im Projekt nur direkt bei OpenAI
    _env(monkeypatch, STEPSALES_VARIANT="gptlive", OPENAI_API_KEY="sk-test-not-real")
    settings = load_settings()
    assert settings.gptlive_backend == "openai"
    assert settings.model == "openai/gpt-live-1.1"


def test_inference_fallback_by_secret(monkeypatch) -> None:
    _env(
        monkeypatch,
        STEPSALES_VARIANT="gptlive",
        STEPSALES_GPTLIVE_BACKEND="inference",
        STEPSALES_MODEL="openai/gpt-live-1",
    )
    settings = load_settings()
    assert (settings.gptlive_backend, settings.model) == ("inference", "openai/gpt-live-1")


def test_inference_backend_alone_falls_back_to_gpt_live_1(monkeypatch) -> None:
    # Graphify PR #555: 1.1 gibt es über Inference im Projekt nicht
    _env(monkeypatch, STEPSALES_VARIANT="gptlive", STEPSALES_GPTLIVE_BACKEND="inference")
    assert load_settings().model == "openai/gpt-live-1"


def test_openai_backend_requires_key(monkeypatch) -> None:
    _env(monkeypatch, STEPSALES_VARIANT="gptlive", STEPSALES_GPTLIVE_BACKEND="openai")
    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_settings()


def test_default_backend_requires_key(monkeypatch) -> None:
    _env(monkeypatch, STEPSALES_VARIANT="gptlive")
    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_settings()


def _real_calls_env(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    """Echte Anrufe möglich: kein Web-Test und STEPSALES_TEST_CALLS_ONLY=false."""
    _env(
        monkeypatch,
        STEPSALES_VARIANT="gptlive",
        OPENAI_API_KEY="sk-test-not-real",
        STEPSALES_TEST_CALLS_ONLY="false",
        LIVEKIT_SIP_OUTBOUND_TRUNK_ID="ST_TEST",
        N8N_TOOLS_WEBHOOK_URL="https://n8n.example/webhook/stepsales-tools",
        N8N_TOOLS_WEBHOOK_SECRET="secret",
        **values,
    )
    monkeypatch.setenv("STEPSALES_WEB_TEST", "false")


def test_global_openai_endpoint_blocked_when_real_calls_possible(monkeypatch) -> None:
    _real_calls_env(monkeypatch)
    with pytest.raises(ConfigError, match="EU-Endpunkt"):
        load_settings()


@pytest.mark.parametrize("url", ["https://api.openai.com/v1", "https://us.api.openai.com/v1"])
def test_non_eu_openai_endpoint_blocked_when_real_calls_possible(monkeypatch, url) -> None:
    _real_calls_env(monkeypatch, OPENAI_BASE_URL=url)
    with pytest.raises(ConfigError, match="EU-Endpunkt"):
        load_settings()


@pytest.mark.parametrize("url", ["https://eu.api.openai.com/v1", "https://eu.api.openai.com/v1/"])
def test_eu_openai_endpoint_allows_real_calls(monkeypatch, url) -> None:
    _real_calls_env(monkeypatch, OPENAI_BASE_URL=url)
    assert load_settings().test_calls_only is False


def test_global_openai_endpoint_allowed_for_test_calls(monkeypatch) -> None:
    _real_calls_env(monkeypatch)
    monkeypatch.setenv("STEPSALES_TEST_CALLS_ONLY", "true")
    assert load_settings().test_calls_only is True


def test_global_openai_endpoint_allowed_in_web_test(monkeypatch) -> None:
    _real_calls_env(monkeypatch)
    monkeypatch.setenv("STEPSALES_WEB_TEST", "true")
    monkeypatch.delenv("LIVEKIT_SIP_OUTBOUND_TRUNK_ID")  # Web-Test läuft ohne SIP
    assert load_settings().web_test is True


def test_inference_backend_not_affected_by_endpoint_rule(monkeypatch) -> None:
    _real_calls_env(monkeypatch, STEPSALES_GPTLIVE_BACKEND="inference")
    assert load_settings().gptlive_backend == "inference"


def test_openai_backend_irrelevant_for_gemini(monkeypatch) -> None:
    _env(monkeypatch, STEPSALES_VARIANT="gemini", STEPSALES_GPTLIVE_BACKEND="openai")
    assert load_settings().variant == "gemini"


def test_unknown_backend_refused(monkeypatch) -> None:
    _env(monkeypatch, STEPSALES_VARIANT="gptlive", STEPSALES_GPTLIVE_BACKEND="azure")
    with pytest.raises(ConfigError, match="inference"):
        load_settings()


def test_openai_backend_builds_plugin_model(monkeypatch) -> None:
    from livekit.plugins.openai.realtime import GPTLiveModel

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")
    settings = dataclasses.replace(
        make_settings(),
        variant="gptlive",
        model=DEFAULT_MODELS["gptlive"],  # Produktions-Default mit Inference-Präfix
        voice="marin",
        gptlive_backend="openai",
    )
    model = build_llm(settings, "backend")
    assert isinstance(model, GPTLiveModel)
    assert model._opts.model == "gpt-live-1.1"


def test_openai_model_id_strips_inference_prefix() -> None:
    from stepsales_agent.models import openai_model_id

    assert openai_model_id("openai/gpt-live-1") == "gpt-live-1"
    assert openai_model_id("gpt-live-1") == "gpt-live-1"
    assert openai_model_id("openai/gpt-live-1.1") == "gpt-live-1.1"
