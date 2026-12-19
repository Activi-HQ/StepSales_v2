"""#505: Aufzeichnung bei LiveKit ausdrücklich steuern (ADR-0037, Entscheidung Denis E2, #504)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from stepsales_agent.config import load_settings

BASE_ENV = {
    "STEPSALES_VARIANT": "gptlive",
    "N8N_TOOLS_WEBHOOK_URL": "https://n8n.example.com/webhook/stepsales-tools",
    "N8N_TOOLS_WEBHOOK_SECRET": "TESTSECRET",
    "LIVEKIT_SIP_OUTBOUND_TRUNK_ID": "ST_TEST",
    "OPENAI_API_KEY": "sk-test-not-real",
}
MAIN = Path(__file__).resolve().parents[1] / "src" / "stepsales_agent" / "main.py"


def _settings(monkeypatch: pytest.MonkeyPatch, record: str | None) -> bool:
    for key, value in BASE_ENV.items():
        monkeypatch.setenv(key, value)
    for key in ("STEPSALES_WEB_TEST", "STEPSALES_ROLE"):
        monkeypatch.delenv(key, raising=False)
    if record is None:
        monkeypatch.delenv("STEPSALES_RECORD", raising=False)
    else:
        monkeypatch.setenv("STEPSALES_RECORD", record)
    return load_settings().record


def test_record_is_on_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _settings(monkeypatch, None) is True


@pytest.mark.parametrize("raw", ["false", "FALSE", " False "])
def test_only_false_turns_recording_off(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    assert _settings(monkeypatch, raw) is False  # Leerzeichen entfernt _env()


@pytest.mark.parametrize("raw", ["true", "", "0", "nein", "off"])
def test_anything_else_keeps_recording_on(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    assert _settings(monkeypatch, raw) is True


def test_every_session_start_passes_record_explicitly() -> None:
    # Ohne record= folgt das SDK der Projekt-Einstellung; ein Umschalten dort
    # darf das Verhalten nicht still ändern.
    tree = ast.parse(MAIN.read_text(encoding="utf-8"))
    starts = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "start"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "session"
    ]
    assert len(starts) == 2
    for call in starts:
        kw = {k.arg: k.value for k in call.keywords}
        assert "record" in kw
        assert ast.unparse(kw["record"]) == "settings.record"
