"""Laufzeitkonfiguration aus Umgebungsvariablen.

Ein Prozess bedient genau einen Agent-Namen (LiveKit registriert pro Server einen Namen).
Alle Agents laufen aus demselben Code (ADR-0003, ADR-0021):

- ``STEPSALES_VARIANT`` wählt Modell und registrierten Namen (``stepsales-gptlive``/``-gemini``),
- ``STEPSALES_ROLE=inbound`` macht daraus den Inbound-Agenten ``stepsales-inbound``,
- ``LIVEKIT_AGENT_DEPLOYMENT=gemini`` (Non-Production-Deployment von ``stepsales-gptlive``)
  schaltet auf das Gemini-Modell um; der registrierte Name bleibt der des Agents.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlsplit

Variant = Literal["gptlive", "gemini"]
Role = Literal["outbound", "inbound"]
INBOUND_AGENT_NAME = "stepsales-inbound"
# Name des Non-Production-Deployments, das Gemini fährt (ADR-0021)
GEMINI_DEPLOYMENT = "gemini"

AGENT_NAMES: dict[Variant, str] = {
    "gptlive": "stepsales-gptlive",
    "gemini": "stepsales-gemini",
}

# Modell-IDs laut LiveKit-Inference-Doku (verifiziert 2026-11-25; Gemini erneut am 2026-12-14):
# https://docs.livekit.io/agents/models/realtime/gpt-live/ und .../realtime/gemini/
# Gemini über Inference laut Doku vom 2026-12-14: google/gemini-3.8-live (Alias
# google/gemini-live, mit EU-Endpunkt), google/gemini-3.8-live-extended-thinking und
# google/gemini-4-live. Welches gilt, entscheidet #370; bis dahin bleibt der Wert unverändert.
# #549 (Entscheidung Denis 2026-12-18, 21:03 und 22:05): GPT-Live, direkt über OpenAI
# (Backend-Voreinstellung unten). LiveKit Inference bietet 1.1 im Projekt nicht an: die
# EU-Region-Restriction ist an und 1.1 hat dort keinen EU-Endpunkt (list_models, Pin eu,
# 2026-12-18). Rückfall: STEPSALES_GPTLIVE_BACKEND=inference + STEPSALES_MODEL=openai/gpt-live-1.
# #580 (Entscheidung Denis 2026-12-21): GPT-Live 1.2, weiter direkt über OpenAI und über den
# globalen Endpunkt (OPENAI_BASE_URL leer). 1.2 ist NICHT EU-datenresidenzfähig: in der
# OpenAI-Tabelle „Which models and features are eligible for data residency?“ stehen für
# /v1/live/sessions nur gpt-live-1 und gpt-live-1.1. Der geparkte EU-Weg (Discussion #558)
# bräuchte deshalb 1.1; LiveKit Inference führt 1.2 gar nicht. Bewusst so entschieden.
DEFAULT_MODELS: dict[Variant, str] = {
    "gptlive": "openai/gpt-live-1.2",
    "gemini": "google/gemini-3.8-live",
}

# Rückfall über LiveKit Inference (STEPSALES_GPTLIVE_BACKEND=inference ohne STEPSALES_MODEL)
INFERENCE_FALLBACK_MODEL = "openai/gpt-live-1"

# Backend-Responses-Modell bei GPT-Live (delegation="responses"): es macht das Reasoning und
# entscheidet, welche Tools gerufen werden; das Sprachmodell spricht nur. #578 (Denis,
# 2026-12-21): gpt-6-luna — von OpenAI in der Delegations-Doku als Startwert empfohlen
# ("Start with gpt-6-luna, or try gpt-6-sol for more complex backend tasks").
# Der Wert geht roh an die Responses-API und läuft NICHT durch openai_model_id(): deshalb der
# nackte Slug, kein "openai/"-Präfix. Ohne ihn gälte der SDK-Default (gpt-5.6-luna) — fremder
# Code, der sich mit einem SDK-Update ändern kann (ADR-0013). Das Secret
# STEPSALES_GPTLIVE_BACKEND_MODEL gewinnt.
DEFAULT_BACKEND_MODEL = "gpt-6-luna"

# Stimmen: GPT-Live-Stimmen aus GPTLiveVoices (SDK 1.8.13), Gemini-Stimmen aus der
# Google-Voice-Liste. Weiblich passend zur Persona; per Hörtest final festlegen.
DEFAULT_VOICES: dict[Variant, str] = {
    "gptlive": "marin",
    "gemini": "Kore",
}


class ConfigError(ValueError):
    """Pflichtwert fehlt oder ist ungültig."""


def _env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip()


def _env_float(name: str, default: float) -> float:
    raw = _env(name)
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} muss eine Zahl sein, ist aber {raw!r}") from exc
    if not math.isfinite(value):  # "inf"/"nan" schalteten die Gesprächsgrenze ab (#640)
        raise ConfigError(f"{name} muss eine endliche Zahl sein, ist aber {raw!r}")
    return value


def _drop_blank_openai_base_url() -> None:
    """Ein leeres OPENAI_BASE_URL verschwindet aus der Umgebung (#586).

    Die SDKs lesen die Variable selbst und kennen kein „leer heißt Standard“:

    * ``livekit/agents/llm/_realtime/gpt_live.py`` nimmt
      ``os.getenv("OPENAI_BASE_URL", OPENAI_BASE_URL)`` — ein leerer Wert überstimmt den
      Standard ``https://api.openai.com/v1``.
    * ``openai/_client_auth.py`` nimmt ``os.environ.get("OPENAI_BASE_URL")`` ohne Standard.

    Die Folge ist ``UnsupportedProtocol: Request URL is missing an 'http://' or 'https://'
    protocol`` — und zwar erst beim **ersten Anruf**, nicht beim Start. Hier gilt leer
    deshalb als „nicht gesetzt“; die Zusage „leer = globaler Endpunkt“ stimmt damit wirklich.
    """
    if _env("OPENAI_BASE_URL") is None:
        os.environ.pop("OPENAI_BASE_URL", None)


@dataclass(frozen=True)
class Settings:
    variant: Variant
    agent_name: str
    model: str
    voice: str
    backend_model: str | None
    tools_webhook_url: str
    tools_webhook_secret: str
    tools_timeout_s: float
    sip_outbound_trunk_id: str | None
    max_call_seconds: float
    company_name: str
    persona_name: str
    timezone: str
    langfuse_enabled: bool
    test_calls_only: bool
    # Browser-Test ohne SIP und mit simulierten Tools (docs/runbooks/deploy-agents.md)
    web_test: bool = False
    # #360: nur im Web-Test – Hormon-Modul im fiktiven Lead einschalten
    # (STEPSALES_WEB_TEST_HORMONES).
    # Im echten Betrieb kommt der Schalter nur aus Config.hormones_enabled über n8n.
    web_test_hormones: bool = False
    # GPT-Live: "inference" = LiveKit Inference (Guthaben LiveKit), "openai" = direkt mit
    # eigenem OPENAI_API_KEY (ADR-0013). Gemini nutzt immer LiveKit Inference.
    gptlive_backend: str = "openai"
    # Vertragspartner hinter der Marke (ADR-0017): „StepSales, eine Marke der Step2Job GmbH“
    company_owner: str = "Step2Job GmbH"
    role: Role = "outbound"
    # Name in Tool-Aufrufen, Airtable und Tracing; weicht vom registrierten Namen ab, wenn ein
    # Non-Production-Deployment ein anderes Modell fährt (Gemini-Deployment von stepsales-gptlive)
    report_name: str = ""
    inbound_webhook_url: str = ""
    # Inbound bis zum Pilot: nur Anrufe von diesen Nummern annehmen (E.164, kommagetrennt)
    inbound_test_numbers: tuple[str, ...] = ()
    # #483: Transkript am Gesprächsende an n8n schicken. Leer = aus (Voreinstellung).
    transcript_webhook_url: str = ""
    # Bis Frist und Hinweis im Gespräch entschieden sind (#4): nur Testgespräche ablegen.
    transcript_test_only: bool = True
    # #505 (Entscheidung Denis E2, #504): Aufzeichnung bei LiveKit (Ton, Transkript, Traces, Logs)
    # ausdrücklich an, statt der Projekt-Einstellung zu folgen. Nur genau "false" schaltet sie ab.
    record: bool = True

    @property
    def is_inbound(self) -> bool:
        return self.role == "inbound"

    @property
    def label(self) -> str:
        return self.report_name or self.agent_name

    @property
    def brand_line(self) -> str:
        return f"{self.company_name}, eine Marke der {self.company_owner}"

    @property
    def is_gptlive(self) -> bool:
        return self.variant == "gptlive"


def _is_safe_webhook_url(url: str) -> bool:
    """https mit Host, oder http nur für genau diesen Rechner (lokale Entwicklung).
    Der Host wird gelesen, nicht der Textanfang: „http://localhost.example.com“ zählt nicht."""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
    except ValueError:
        return False
    if parts.scheme == "https":
        return bool(host)
    return parts.scheme == "http" and host in {"localhost", "127.0.0.1", "::1"}


def load_settings() -> Settings:
    # vor allem anderen: die Umgebung normalisieren, bevor ein SDK sie liest (#586)
    _drop_blank_openai_base_url()

    variant_raw = (_env("STEPSALES_VARIANT") or "").lower()
    if variant_raw not in AGENT_NAMES:
        raise ConfigError(
            "STEPSALES_VARIANT muss 'gptlive' oder 'gemini' sein "
            f"(gesetzt: {variant_raw or 'leer'})"
        )
    variant: Variant = variant_raw  # type: ignore[assignment]
    registered_name = AGENT_NAMES[variant]
    report_name = registered_name
    deployment = (_env("LIVEKIT_AGENT_DEPLOYMENT", "") or "").lower()
    if deployment == GEMINI_DEPLOYMENT and variant == "gptlive":
        # gleicher Agent, anderes Modell; in Airtable als Gemini sichtbar (A/B-Auswertung)
        variant = "gemini"
        report_name = AGENT_NAMES["gemini"]

    # Secrets gelten für alle Deployments eines Agents: Gemini-Deployment liest eigene Schlüssel,
    # sonst würde ein STEPSALES_MODEL für GPT-Live das Gemini-Modell überschreiben
    gemini_deployment = report_name == AGENT_NAMES["gemini"] and registered_name != report_name
    model_key = "STEPSALES_GEMINI_MODEL" if gemini_deployment else "STEPSALES_MODEL"
    voice_key = "STEPSALES_GEMINI_VOICE" if gemini_deployment else "STEPSALES_VOICE"

    role_raw = (_env("STEPSALES_ROLE", "outbound") or "outbound").lower()
    if role_raw not in ("outbound", "inbound"):
        raise ConfigError("STEPSALES_ROLE muss 'outbound' oder 'inbound' sein")
    role: Role = role_raw  # type: ignore[assignment]
    if role == "inbound":
        registered_name = report_name = INBOUND_AGENT_NAME

    web_test = (_env("STEPSALES_WEB_TEST", "false") or "false").lower() == "true"
    trunk = _env("LIVEKIT_SIP_OUTBOUND_TRUNK_ID")
    if web_test and trunk:
        # fail-closed: ein Test-Deployment darf nie wählen können
        raise ConfigError("STEPSALES_WEB_TEST und LIVEKIT_SIP_OUTBOUND_TRUNK_ID schließen sich aus")

    url = _env("N8N_TOOLS_WEBHOOK_URL")
    secret = _env("N8N_TOOLS_WEBHOOK_SECRET")
    if web_test:
        # Tools sind im Web-Test simuliert; n8n wird nie aufgerufen
        url, secret = url or "", secret or ""
    else:
        if not url or not secret:
            raise ConfigError("N8N_TOOLS_WEBHOOK_URL und N8N_TOOLS_WEBHOOK_SECRET sind Pflicht")
        if not url.startswith("https://") and not url.startswith("http://localhost"):
            raise ConfigError("N8N_TOOLS_WEBHOOK_URL muss https verwenden")

    inbound_url = _env("N8N_INBOUND_WEBHOOK_URL") or ""
    if role == "inbound" and not web_test:
        if not inbound_url and url and url.endswith("/stepsales-tools"):
            inbound_url = url[: -len("stepsales-tools")] + "stepsales-inbound"
        if not inbound_url.startswith("https://") and not inbound_url.startswith(
            "http://localhost"
        ):
            raise ConfigError("Inbound braucht N8N_INBOUND_WEBHOOK_URL (https)")
    # Im Web-Test wird nie gesendet: die Adresse zählt dort nicht und wird nicht geprüft.
    transcript_url = "" if web_test else _env("N8N_TRANSCRIPT_WEBHOOK_URL") or ""
    if transcript_url and not _is_safe_webhook_url(transcript_url):
        raise ConfigError("N8N_TRANSCRIPT_WEBHOOK_URL muss https verwenden")
    test_numbers = tuple(
        n.strip()
        for n in (_env("STEPSALES_INBOUND_TEST_NUMBERS", "") or "").split(",")
        if n.strip()
    )

    # #549: Voreinstellung "openai" (GPT-Live 1.1 gibt es nur direkt bei OpenAI)
    gptlive_backend = (_env("STEPSALES_GPTLIVE_BACKEND", "openai") or "openai").lower()
    if gptlive_backend not in ("inference", "openai"):
        raise ConfigError("STEPSALES_GPTLIVE_BACKEND muss 'inference' oder 'openai' sein")
    if variant != "gptlive":
        # Gemini läuft immer über LiveKit Inference; das gemeinsame Secret gilt nur für GPT-Live
        gptlive_backend = "inference"
    if variant == "gptlive" and gptlive_backend == "openai" and not _env("OPENAI_API_KEY"):
        # fail-fast beim Start statt Abbruch mitten im ersten Gespräch
        raise ConfigError("STEPSALES_GPTLIVE_BACKEND=openai braucht das Secret OPENAI_API_KEY")
    test_calls_only = (_env("STEPSALES_TEST_CALLS_ONLY", "true") or "true").lower() != "false"

    default_model = DEFAULT_MODELS[variant]
    if variant == "gptlive" and gptlive_backend == "inference":
        # #549: LiveKit Inference bietet GPT-Live 1.1 im Projekt nicht an (EU-Region-Restriction)
        default_model = INFERENCE_FALLBACK_MODEL

    # #578: Das Backend-Modell gilt nur für GPT-Live; Gemini hat kein delegiertes Backend.
    # Das Secret gewinnt, sonst die Voreinstellung aus dem Code (nie der SDK-Default).
    backend_model = _env("STEPSALES_GPTLIVE_BACKEND_MODEL")
    if variant == "gptlive" and not backend_model:
        backend_model = DEFAULT_BACKEND_MODEL

    langfuse = all(
        _env(k) for k in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_BASE_URL")
    )

    return Settings(
        variant=variant,
        agent_name=registered_name,
        model=_env(model_key) or default_model,
        voice=_env(voice_key, DEFAULT_VOICES[variant]) or DEFAULT_VOICES[variant],
        backend_model=backend_model,
        tools_webhook_url=url,
        tools_webhook_secret=secret,
        tools_timeout_s=_env_float("STEPSALES_TOOLS_TIMEOUT_S", 8.0),
        sip_outbound_trunk_id=trunk,
        max_call_seconds=_env_float("STEPSALES_MAX_CALL_SECONDS", 600.0),
        company_name=_env("STEPSALES_COMPANY_NAME", "StepSales") or "StepSales",
        persona_name=_env("STEPSALES_PERSONA_NAME", "Lena Berger") or "Lena Berger",
        timezone=_env("STEPSALES_TIMEZONE", "Europe/Berlin") or "Europe/Berlin",
        langfuse_enabled=langfuse,
        # bis zum Pilot (Stufe 6) nimmt der Agent nur Testanrufe an – zusätzlich zum Dispatcher
        test_calls_only=test_calls_only,
        web_test=web_test,
        web_test_hormones=web_test
        and (_env("STEPSALES_WEB_TEST_HORMONES", "false") or "false").lower() == "true",
        gptlive_backend=gptlive_backend,
        company_owner=_env("STEPSALES_COMPANY_OWNER", "Step2Job GmbH") or "Step2Job GmbH",
        role=role,
        report_name=report_name,
        inbound_webhook_url=inbound_url,
        inbound_test_numbers=test_numbers,
        transcript_webhook_url=transcript_url,
        transcript_test_only=(_env("STEPSALES_TRANSCRIPT_TEST_ONLY", "true") or "true").lower()
        != "false",
        record=(_env("STEPSALES_RECORD", "true") or "true").lower() != "false",
    )
