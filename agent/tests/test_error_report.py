"""#697: Technische Fehler eines Gesprächs landen über report_error im Fehler-Log. Daten fiktiv."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from n8n_code import extract_js, first_json, load_src, run_node

from stepsales_agent.error_report import MAX_ERRORS, ErrorCollector
from stepsales_agent.n8n_client import ToolsUnavailable

lk = logging.getLogger("livekit.agents")


class Client:
    def __init__(self, error: Exception | None = None) -> None:
        self.sent: list[tuple[str, dict[str, Any]]] = []
        self.error = error

    async def call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        self.sent.append((tool, args))
        if self.error:
            raise self.error
        return {}


@pytest.fixture
def collector() -> Iterator[ErrorCollector]:
    c = ErrorCollector()
    yield c
    logging.getLogger().removeHandler(c)


async def test_errors_are_bundled_without_values(collector: ErrorCollector) -> None:
    lk.warning("nur eine Warnung")
    lk.error("the model did not start speaking")
    lk.error("the model did not start speaking")
    lk.error("invalid metadata: %s", "Anna Test")
    lk.error("call to 0151 234-5678 / anna@example.invalid / https://x.test/?key=1 failed")
    try:
        raise ValueError("Gesprächsinhalt")
    except ValueError:
        lk.exception("dial failed")
    client = Client()
    await collector.report(client, test=True)
    [(tool, args)] = client.sent
    assert tool == "report_error" and args["test"] is True
    assert args["errors"] == [
        "livekit.agents: the model did not start speaking ×2",
        "livekit.agents: invalid metadata",
        "livekit.agents: call to … / … / … failed",
        "livekit.agents: dial failed (ValueError)",
    ]


async def test_exception_text_inside_the_message_is_dropped(collector: ErrorCollector) -> None:
    # so bauen LiveKit und asyncio ihre Meldungen (f-String, mehrere Zeilen)
    lk.error(f"AgentSession is closing due to unrecoverable error: {ValueError('Anna Test')}")
    lk.error(f"error in participant entrypoint run for '{'Anna Test'}'")
    logging.getLogger("asyncio").error(
        "Task exception was never retrieved\nfuture: <Task exception=ValueError('Anna Test')>"
    )
    assert list(collector.counts) == [
        "livekit.agents: AgentSession is closing due to unrecoverable error",
        "livekit.agents: error in participant entrypoint run for …",
        "asyncio: Task exception was never retrieved",
    ]


async def test_nothing_is_sent_without_errors_and_after_the_report(
    collector: ErrorCollector,
) -> None:
    client = Client()
    await collector.report(client, test=False)
    lk.error("zu spät")
    assert client.sent == [] and not collector.counts


async def test_flood_is_capped_and_failed_report_does_not_raise(collector: ErrorCollector) -> None:
    for name in "abcdefghijklmnop":
        lk.error(f"Fehler {name}")
    client = Client(ToolsUnavailable("n8n weg"))
    await collector.report(client, test=False)
    assert len(client.sent[0][1]["errors"]) == MAX_ERRORS


# ---------- n8n ----------


@pytest.fixture(scope="module")
def src() -> str:
    return load_src("agent-tools.ts")


def _validate(src: str, **overrides: Any) -> dict[str, Any]:
    body = {
        "tool": "report_error",
        "call_id": "inbound-abc",
        "lead_id": "",
        "agent": "stepsales-inbound",
        "seq": 4,
        "args": {"errors": ["livekit.agents: x"], "test": True},
        **overrides,
    }
    headers = {"idempotency-key": f"{body['call_id']}:{body['tool']}:{body['seq']}"}
    data = {"headers": headers, "body": body}
    return first_json(run_node(extract_js(src, "Validate request"), input_json=data))


def test_only_the_error_report_works_without_a_lead(src: str) -> None:
    assert _validate(src)["valid"] is True
    assert _validate(src, lead_id="falsch")["valid"] is False
    assert _validate(src, tool="log_call_outcome")["valid"] is False


@pytest.mark.parametrize("errors", [["a: x", "b: y"], None, "kein Array"])
def test_entry_for_the_error_log(src: str, errors: Any) -> None:
    req = _validate(src, args={"errors": errors, "test": True})
    nodes = {"Validate request": [req]}
    out = first_json(run_node(extract_js(src, "Error report: entry"), nodes=nodes))
    # seq: eine zweite Meldung im selben Anruf überschreibt die erste nicht
    assert out["Kurztext"] == "Fehler der Agentin · inbound-abc · 4"
    assert (out["Stufe"], out["Quelle"], out["Testdaten"]) == ("error", "agent", True)
    first = "- a: x\n- b: y\n" if isinstance(errors, list) else "- ohne Angabe\n"
    assert out["Meldung"].startswith(first)


def test_report_branches_off_before_lead_and_never_stops_dialing(src: str) -> None:
    flow = src.split("export default workflow(", 1)[1]
    assert ".onTrue(errorEntry.to(errorStore.to(respondError)))" in flow
    assert ".onFalse(loadConfig.to(getLead.to(" in flow
    store = src[src.index("name: 'Error report: store'") :][:500]
    # ohne das liefe ein Airtable-Fehler in den Fehler-Stopp, der das Wählen abschaltet
    assert "onError: 'continueRegularOutput'" in store
