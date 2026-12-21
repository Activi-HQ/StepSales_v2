"""Modellwahl je Variante, Rolle und Deployment (#371, ADR-0003, ADR-0021).

Hält fest, was ``load_settings`` und ``build_llm`` heute liefern. Welches Gemini-Modell gilt und
ob Gemini auch eingehende Anrufe annimmt, entscheidet #370; ändert sich danach eine Zeile der
Tabelle, ist das eine Änderung an den Agent-Einstellungen (``docs/testing/CHANGE-RULES.md``).
"""

from __future__ import annotations

import dataclasses
import inspect

import pytest
from conftest import make_settings
from livekit.agents import inference

from stepsales_agent.config import DEFAULT_MODELS, DEFAULT_VOICES, load_settings
from stepsales_agent.models import build_llm, build_vad

GPT = DEFAULT_MODELS["gptlive"]
GEMINI = DEFAULT_MODELS["gemini"]
ENV_KEYS = (
    "STEPSALES_VARIANT",
    "STEPSALES_ROLE",
    "LIVEKIT_AGENT_DEPLOYMENT",
    "STEPSALES_MODEL",
    "STEPSALES_VOICE",
    "STEPSALES_GEMINI_MODEL",
    "STEPSALES_GEMINI_VOICE",
    "STEPSALES_GPTLIVE_BACKEND",
    "STEPSALES_WEB_TEST",
    "OPENAI_API_KEY",
    "LIVEKIT_SIP_OUTBOUND_TRUNK_ID",
    "N8N_INBOUND_WEBHOOK_URL",
)


def _env(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    base = {
        "N8N_TOOLS_WEBHOOK_URL": "https://n8n.example/webhook/stepsales-tools",
        "N8N_TOOLS_WEBHOOK_SECRET": "secret",
        # #549: GPT-Live läuft per Voreinstellung direkt über OpenAI und braucht den Key
        "OPENAI_API_KEY": "sk-test-not-real",
    }
    base.update(values)
    for key, value in base.items():
        monkeypatch.setenv(key, value)


def test_default_ids_as_in_the_livekit_docs() -> None:
    # LiveKit-Doku „Gemini Live API“ und „GPT-Live“, gelesen 2026-12-14 (Kommentar in config.py).
    assert DEFAULT_MODELS == {"gptlive": "openai/gpt-live-1.2", "gemini": "google/gemini-3.8-live"}
    assert DEFAULT_VOICES == {"gptlive": "marin", "gemini": "Kore"}


# Variante, Rolle, Deployment -> registrierter Name, Name in Airtable/Tracing, Variante, Modell
MATRIX = [
    ("gptlive", "outbound", "", "stepsales-gptlive", "stepsales-gptlive", "gptlive", GPT),
    ("gptlive", "outbound", "production", "stepsales-gptlive", "stepsales-gptlive", "gptlive", GPT),
    ("gptlive", "outbound", "dev-test", "stepsales-gptlive", "stepsales-gptlive", "gptlive", GPT),
    ("gptlive", "outbound", "gemini", "stepsales-gptlive", "stepsales-gemini", "gemini", GEMINI),
    ("gptlive", "outbound", "Gemini", "stepsales-gptlive", "stepsales-gemini", "gemini", GEMINI),
    ("gptlive", "inbound", "", "stepsales-inbound", "stepsales-inbound", "gptlive", GPT),
    ("gptlive", "inbound", "production", "stepsales-inbound", "stepsales-inbound", "gptlive", GPT),
    # Inbound im Deployment „gemini“: Modell Gemini, Name bleibt in LiveKit und Airtable Inbound.
    ("gptlive", "inbound", "gemini", "stepsales-inbound", "stepsales-inbound", "gemini", GEMINI),
    ("gemini", "outbound", "", "stepsales-gemini", "stepsales-gemini", "gemini", GEMINI),
    ("gemini", "outbound", "gemini", "stepsales-gemini", "stepsales-gemini", "gemini", GEMINI),
    ("gemini", "inbound", "", "stepsales-inbound", "stepsales-inbound", "gemini", GEMINI),
]


@pytest.mark.parametrize(
    ("variant", "role", "deployment", "registered", "label", "effective", "model"), MATRIX
)
def test_model_by_variant_role_and_deployment(
    monkeypatch: pytest.MonkeyPatch,
    variant: str,
    role: str,
    deployment: str,
    registered: str,
    label: str,
    effective: str,
    model: str,
) -> None:
    _env(
        monkeypatch,
        STEPSALES_VARIANT=variant,
        STEPSALES_ROLE=role,
        LIVEKIT_AGENT_DEPLOYMENT=deployment,
    )
    s = load_settings()
    assert (s.agent_name, s.label, s.variant, s.model) == (registered, label, effective, model)
    assert s.voice == DEFAULT_VOICES[effective]
    assert s.is_inbound == (role == "inbound")
    assert s.is_gptlive == (effective == "gptlive")


@pytest.mark.parametrize("role", ["outbound", "inbound"])
def test_gemini_deployment_reads_only_its_own_model_and_voice(
    monkeypatch: pytest.MonkeyPatch, role: str
) -> None:
    # Die Secrets gelten für alle Deployments eines Agents: Die Werte für GPT-Live dürfen das
    # Gemini-Deployment nicht umstellen, und umgekehrt.
    shared = {
        "STEPSALES_VARIANT": "gptlive",
        "STEPSALES_ROLE": role,
        "STEPSALES_MODEL": "openai/fiktiv-live",
        "STEPSALES_VOICE": "fiktiv-gpt",
        "STEPSALES_GEMINI_MODEL": "google/fiktiv-live",
        "STEPSALES_GEMINI_VOICE": "fiktiv-gemini",
    }
    _env(monkeypatch, LIVEKIT_AGENT_DEPLOYMENT="gemini", **shared)
    s = load_settings()
    assert (s.variant, s.model, s.voice) == ("gemini", "google/fiktiv-live", "fiktiv-gemini")

    _env(monkeypatch, LIVEKIT_AGENT_DEPLOYMENT="production", **shared)
    s = load_settings()
    assert (s.variant, s.model, s.voice) == ("gptlive", "openai/fiktiv-live", "fiktiv-gpt")


def test_gemini_as_own_agent_reads_the_general_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    # STEPSALES_VARIANT=gemini (eigener Agent, ADR-0003): dort gelten STEPSALES_MODEL und _VOICE.
    _env(
        monkeypatch,
        STEPSALES_VARIANT="gemini",
        STEPSALES_MODEL="google/fiktiv-live",
        STEPSALES_VOICE="fiktiv",
        STEPSALES_GEMINI_MODEL="google/anderes-live",
        STEPSALES_GEMINI_VOICE="andere",
    )
    s = load_settings()
    assert (s.model, s.voice) == ("google/fiktiv-live", "fiktiv")


def test_gemini_deployment_needs_no_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    # Das gemeinsame Secret STEPSALES_GPTLIVE_BACKEND=openai gilt nur für GPT-Live.
    _env(
        monkeypatch,
        STEPSALES_VARIANT="gptlive",
        LIVEKIT_AGENT_DEPLOYMENT="gemini",
        STEPSALES_GPTLIVE_BACKEND="openai",
    )
    monkeypatch.delenv("OPENAI_API_KEY")  # Gemini darf den Key nicht brauchen
    settings = load_settings()
    assert settings.variant == "gemini"
    assert settings.gptlive_backend == "inference"


@pytest.fixture
def fake_livekit_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    # Die Modell-Klassen verlangen beim Anlegen einen Schlüssel; verbunden wird hier nichts.
    monkeypatch.delenv("LIVEKIT_INFERENCE_API_KEY", raising=False)
    monkeypatch.delenv("LIVEKIT_INFERENCE_API_SECRET", raising=False)
    monkeypatch.setenv("LIVEKIT_API_KEY", "fiktiv-kein-echter-key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "fiktiv-kein-echtes-secret")


@pytest.mark.usefixtures("fake_livekit_keys")
@pytest.mark.parametrize("role", ["outbound", "inbound"])
def test_gemini_runs_as_realtime_model_without_backend_and_own_vad(role: str) -> None:
    settings = dataclasses.replace(make_settings("gemini"), role=role)  # type: ignore[arg-type]
    model = build_llm(settings, "nur für das Backend-Modell von GPT-Live")
    assert isinstance(model, inference.RealtimeModel)
    assert not isinstance(model, inference.DuplexModel)
    assert model.model == "google/gemini-3.8-live"
    # Gemini erkennt Sprechpausen selbst (LiveKit-Doku „Turn detection“, gelesen 2026-12-14).
    assert build_vad(settings) is None


@pytest.mark.usefixtures("fake_livekit_keys")
def test_gptlive_keeps_duplex_model_and_vad() -> None:
    # Inference-Weg bleibt als Rückfall per Secret (#549); Voreinstellung ist "openai"
    settings = dataclasses.replace(make_settings("gptlive"), gptlive_backend="inference")
    assert isinstance(build_llm(settings, "backend"), inference.DuplexModel)
    assert build_vad(settings) is not None


def test_inference_realtime_model_has_no_tool_behavior_option() -> None:
    # Befund für #371: Laut LiveKit-Doku (gelesen 2026-12-14) ist ``tool_behavior`` ein Parameter
    # des Google-Plugins. ``inference.RealtimeModel`` kennt ihn im gepinnten SDK nicht. Ob Tools
    # blockieren sollen, hängt deshalb am Zugang (#370, Punkt 3). Schlägt dieser Test nach einem
    # SDK-Update fehl, gibt es die Option auch über Inference: #371 neu prüfen.
    params = inspect.signature(inference.RealtimeModel.__init__).parameters
    assert "tool_behavior" not in params
