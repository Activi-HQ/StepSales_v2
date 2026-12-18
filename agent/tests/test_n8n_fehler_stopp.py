"""Fehler-Stopp (#520, M9; #526): setzt dial_enabled=false und meldet sich auch,
wenn das Schreiben scheitert.

Alle Daten fiktiv.
"""

from __future__ import annotations

import re
from typing import Any

import pytest
from n8n_code import extract_js, first_json, load_src, run_node

SRC = load_src("fehler-stopp.ts")
EVENT = {
    "execution": {
        "id": "1",
        "url": "https://n8n.example/execution/1",
        "error": {"message": "Airtable 503"},
        "lastNodeExecuted": "Find eligible leads",
    },
    "workflow": {"id": "x", "name": "StepSales – Dispatcher"},
}
CONFIG = [
    {"id": "recCFG0000000001", "Schlüssel": "dial_enabled", "Wert": "true"},
    {"id": "recCFG0000000002", "Schlüssel": "alarm_email", "Wert": "alarm@example.com"},
]


def _stop(config: list[dict[str, Any]]) -> list[Any]:
    return run_node(
        extract_js(SRC, "Build stop"),
        nodes={"On workflow error": [EVENT], "Load config": config},
        now="2026-12-18T10:00:00+01:00",
    )


def _alert(turn_off: list[dict[str, Any]]) -> dict[str, Any]:
    stop = first_json(_stop(CONFIG))
    return first_json(
        run_node(
            extract_js(SRC, "Build alert"),
            nodes={"Build stop": [stop], "Turn off dialing": turn_off},
        )
    )


def test_build_stop_turns_dialing_off() -> None:
    out = first_json(_stop(CONFIG))
    assert out["id"] == "recCFG0000000001"
    assert out["Wert"] == "false"
    assert out["Beschreibung"].startswith("Kill-Switch (true/false). AUTO-STOP 18.12.2026 10:00")
    assert out["_mail_to"] == "alarm@example.com"


@pytest.mark.parametrize("config", [[], [{}], [{"id": "recX", "Schlüssel": "anderes"}]])
def test_build_stop_fails_loudly_without_config(config: list[dict[str, Any]]) -> None:
    with pytest.raises(RuntimeError, match="dial_enabled nicht lesbar"):
        _stop(config)


def test_alert_after_successful_stop() -> None:
    out = _alert([{"id": "recCFG0000000001", "fields": {"Wert": "false"}}])
    assert out["stopped"] is True
    assert out["subject"] == "StepSales: Wählen gestoppt (StepSales – Dispatcher)"
    assert not out["body"].startswith("ACHTUNG")


@pytest.mark.parametrize(
    "turn_off",
    [
        [{"error": "Airtable 503"}],  # onError: continueRegularOutput
        [],
        [{"id": "recCFG0000000001", "fields": {"Wert": "true"}}],
    ],
)
def test_alert_warns_when_stop_failed(turn_off: list[dict[str, Any]]) -> None:
    out = _alert(turn_off)
    assert out["stopped"] is False
    assert out["subject"].startswith("StepSales: WÄHLEN NICHT GESTOPPT")
    assert out["body"].startswith("ACHTUNG: Config.dial_enabled konnte nicht auf false gesetzt")
    assert "ausschalten.\n\nDas automatische Wählen sollte gestoppt werden." in out["body"]
    assert out["mail_to"] == "alarm@example.com"


def _block(name: str) -> str:
    start = SRC.index(f"name: '{name}'")
    return SRC[start : SRC.index("\n});", start)]


def test_reads_and_write_retry_and_continue() -> None:
    for name in ("Load config", "Turn off dialing"):
        block = _block(name)
        assert "retryOnFail: true" in block and "maxTries: 3" in block, name
        assert "onError: 'continueRegularOutput'" in block, name


def test_chain_writes_before_it_mails() -> None:
    """#526: Der Schreib-Node hängt in der Kette; die Mail kommt danach und liest das Ergebnis."""
    chain = re.sub(r"\s+", "", SRC[SRC.index("export default workflow") :])
    assert (
        ".add(onError).to(loadConfig).to(buildStop).to(stopDialing).to(buildAlert).to(alertOwner)"
        in chain
    )
    mail = _block("Alert owner")
    assert "$('Build alert').first().json.mail_to" in mail
    assert "onError: 'continueRegularOutput'" in mail
