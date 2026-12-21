"""GPT-Live-Backend: LiveKit Inference (Default) oder direkt OpenAI mit eigenem Key (#30)."""

from __future__ import annotations

import dataclasses
import os

import pytest
from conftest import make_settings

from stepsales_agent.config import DEFAULT_BACKEND_MODEL, DEFAULT_MODELS, ConfigError, load_settings
from stepsales_agent.models import build_llm


def _env(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for key in (
        "STEPSALES_GPTLIVE_BACKEND",
        "STEPSALES_GPTLIVE_BACKEND_MODEL",
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "LIVEKIT_SIP_OUTBOUND_TRUNK_ID",
        "STEPSALES_TEST_CALLS_ONLY",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("STEPSALES_WEB_TEST", "true")
    for key, value in values.items():
        monkeypatch.setenv(key, value)


def test_default_backend_is_openai_with_gpt_live_1_2(monkeypatch) -> None:
    # #549/#580: GPT-Live gibt es im Projekt nur direkt bei OpenAI, über den globalen Endpunkt
    _env(monkeypatch, STEPSALES_VARIANT="gptlive", OPENAI_API_KEY="sk-test-not-real")
    settings = load_settings()
    assert settings.gptlive_backend == "openai"
    assert settings.model == "openai/gpt-live-1.2"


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


@pytest.mark.parametrize("url", ["", "https://api.openai.com/v1", "https://eu.api.openai.com/v1"])
def test_any_openai_endpoint_allowed_for_real_calls(monkeypatch, url) -> None:
    # #556 (Entscheidung Denis 2026-12-18, 23:14): keine Startsperre ohne EU-Endpunkt mehr
    _real_calls_env(monkeypatch, **({"OPENAI_BASE_URL": url} if url else {}))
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


def test_blank_openai_base_url_would_override_the_sdk_default(monkeypatch) -> None:
    """Belegt, warum der Wächter nötig ist (#586).

    Das Plugin löst die Adresse so auf (gpt_live.py:271):
    ``base_url if is_given(base_url) else os.getenv("OPENAI_BASE_URL", OPENAI_BASE_URL)``.
    Ein leerer Wert ist damit ein *Wert* und überstimmt den Standard — die Verbindung
    scheitert erst beim ersten Anruf.
    """
    from livekit.agents.llm._realtime.gpt_live import OPENAI_BASE_URL as sdk_default

    assert sdk_default == "https://api.openai.com/v1"
    monkeypatch.setenv("OPENAI_BASE_URL", "")
    assert os.getenv("OPENAI_BASE_URL", sdk_default) == ""


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_openai_base_url_is_removed(monkeypatch, blank) -> None:
    # #586: leer heißt „nicht gesetzt“; der globale Endpunkt greift dann von selbst
    _real_calls_env(monkeypatch, OPENAI_BASE_URL=blank)
    load_settings()
    assert "OPENAI_BASE_URL" not in os.environ


def test_openai_base_url_is_passed_through(monkeypatch) -> None:
    # ein echter Wert bleibt unangetastet — der EU-Weg (Discussion #558) darf nicht brechen
    _real_calls_env(monkeypatch, OPENAI_BASE_URL="https://eu.api.openai.com/v1")
    load_settings()
    assert os.environ["OPENAI_BASE_URL"] == "https://eu.api.openai.com/v1"


def test_absent_openai_base_url_stays_absent(monkeypatch) -> None:
    _real_calls_env(monkeypatch)
    load_settings()
    assert "OPENAI_BASE_URL" not in os.environ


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
    assert model._opts.model == "gpt-live-1.2"


def test_openai_model_id_strips_inference_prefix() -> None:
    from stepsales_agent.models import openai_model_id

    assert openai_model_id("openai/gpt-live-1") == "gpt-live-1"
    assert openai_model_id("gpt-live-1") == "gpt-live-1"
    assert openai_model_id("openai/gpt-live-1.2") == "gpt-live-1.2"


# #578: Backend-Responses-Modell. Ohne Voreinstellung im Code gälte der SDK-Default
# (gpt-5.6-luna) — fremder Code, der sich mit einem SDK-Update ändern kann (ADR-0013).


def test_backend_model_defaults_to_gpt_6_luna(monkeypatch) -> None:
    _env(monkeypatch, STEPSALES_VARIANT="gptlive", OPENAI_API_KEY="sk-test-not-real")
    assert DEFAULT_BACKEND_MODEL == "gpt-6-luna"
    assert load_settings().backend_model == "gpt-6-luna"


def test_backend_model_secret_wins(monkeypatch) -> None:
    _env(
        monkeypatch,
        STEPSALES_VARIANT="gptlive",
        OPENAI_API_KEY="sk-test-not-real",
        STEPSALES_GPTLIVE_BACKEND_MODEL="gpt-fiktiv-backend",
    )
    assert load_settings().backend_model == "gpt-fiktiv-backend"


def test_backend_model_absent_for_gemini(monkeypatch) -> None:
    """Gemini hat kein delegiertes Backend; ein gesetztes Secret gilt trotzdem."""
    _env(monkeypatch, STEPSALES_VARIANT="gemini")
    assert load_settings().backend_model is None
    _env(
        monkeypatch,
        STEPSALES_VARIANT="gemini",
        STEPSALES_GPTLIVE_BACKEND_MODEL="gpt-fiktiv-backend",
    )
    assert load_settings().backend_model == "gpt-fiktiv-backend"


def test_backend_model_lands_in_responses_options(monkeypatch) -> None:
    """Der Wert geht roh an die Responses-API: nackter Slug, kein "openai/"-Präfix.

    Nur der Plugin-Weg wird gebaut; ``inference.DuplexModel`` verlangt LIVEKIT_API_KEY.
    """
    _env(monkeypatch, STEPSALES_VARIANT="gptlive", OPENAI_API_KEY="sk-test-not-real")
    settings = load_settings()
    assert settings.gptlive_backend == "openai"
    model = build_llm(settings, "backend")
    assert model._opts.responses["model"] == "gpt-6-luna"


def test_backend_model_is_logged_at_start(monkeypatch, caplog) -> None:
    import logging

    from stepsales_agent.main import build_server

    _env(monkeypatch, STEPSALES_VARIANT="gptlive", OPENAI_API_KEY="sk-test-not-real")
    with caplog.at_level(logging.INFO, logger="stepsales"):
        build_server(load_settings())
    config = [r for r in caplog.records if r.getMessage() == "agent config"]
    assert config and config[0].backend_model == "gpt-6-luna"
    assert not [r for r in caplog.records if r.getMessage().startswith("backend model deviates")]


def test_backend_model_deviation_is_warned(monkeypatch, caplog) -> None:
    """Eine bewusste Abweichung vom Code-Stand ist von einem vergessenen Secret unterscheidbar."""
    import logging

    from stepsales_agent.main import build_server

    _env(
        monkeypatch,
        STEPSALES_VARIANT="gptlive",
        OPENAI_API_KEY="sk-test-not-real",
        STEPSALES_GPTLIVE_BACKEND_MODEL="gpt-fiktiv-backend",
    )
    with caplog.at_level(logging.WARNING, logger="stepsales"):
        build_server(load_settings())
    deviates = [r for r in caplog.records if r.getMessage().startswith("backend model deviates")]
    assert deviates and deviates[0].backend_model == "gpt-fiktiv-backend"
