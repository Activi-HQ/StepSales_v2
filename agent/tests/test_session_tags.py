"""Session Tags (#327): nur Code-Zustand, keine Personendaten, Fehler brechen nichts ab."""

from __future__ import annotations

import ast
import dataclasses
import importlib
import inspect
from types import SimpleNamespace

import pytest
from conftest import ROOM, make_metadata, make_settings

from stepsales_agent import main, session_tags
from stepsales_agent.call_context import parse_metadata
from stepsales_agent.inbound import match_to_context
from stepsales_agent.sales_agent import CallState
from stepsales_agent.session_tags import (
    apply_tags,
    deployment_tag,
    end_tags,
    on_session_end,
    start_tags,
    tag_session_start,
)


class FakeTagger:
    def __init__(self) -> None:
        self.tags: list[str] = []

    def add(self, tag: str, *, metadata: object = None) -> None:
        self.tags.append(tag)


class BrokenTagger:
    def add(self, tag: str, *, metadata: object = None) -> None:
        raise RuntimeError("tagger kaputt")


def make_ctx(job_id: str = "AJ_TEST1", tagger: object | None = None) -> SimpleNamespace:
    return SimpleNamespace(job=SimpleNamespace(id=job_id), tagger=tagger or FakeTagger())


@pytest.fixture(autouse=True)
def _clean_states():
    session_tags._STATES.clear()
    yield
    session_tags._STATES.clear()


def test_outbound_start_tags(monkeypatch) -> None:
    monkeypatch.delenv("LIVEKIT_AGENT_DEPLOYMENT", raising=False)
    call = parse_metadata(make_metadata(), room_name=ROOM)
    tags = start_tags(make_settings(), call)
    assert tags == [
        "role:outbound",
        "test:true",
        "call_type:erstgespraech",
        f"campaign:{call.campaign.id}",
    ]


def test_no_test_tag_for_real_call_and_web_test_counts_as_test() -> None:
    call = parse_metadata(make_metadata(test=False), room_name=ROOM)
    settings = make_settings()
    assert "test:true" not in start_tags(settings, call, deployment=None)
    web = dataclasses.replace(settings, web_test=True)
    assert "test:true" in start_tags(web, call, deployment="")


def test_inbound_start_tags_without_campaign() -> None:
    settings = dataclasses.replace(make_settings(), role="inbound")
    call = match_to_context("inbound-room", "+4930123456789", None)
    tags = start_tags(settings, call, deployment=None)
    assert tags == ["role:inbound", "call_type:inbound"]


def _deployment_tags(tags: list[str]) -> list[str]:
    return [t for t in tags if t.startswith("deployment:")]


def test_deployment_from_env(monkeypatch) -> None:
    """LiveKit-Doku: Produktion leer, sonst Name, lk agent dev = dev-<id>, sonst fehlt."""
    call = parse_metadata(make_metadata(), room_name=ROOM)
    settings = make_settings()
    monkeypatch.setenv("LIVEKIT_AGENT_DEPLOYMENT", "")
    assert _deployment_tags(start_tags(settings, call)) == ["deployment:production"]
    monkeypatch.setenv("LIVEKIT_AGENT_DEPLOYMENT", "Gemini")
    assert _deployment_tags(start_tags(settings, call)) == ["deployment:gemini"]
    monkeypatch.setenv("LIVEKIT_AGENT_DEPLOYMENT", "dev-a1b2c3")
    assert _deployment_tags(start_tags(settings, call)) == ["deployment:dev"]
    monkeypatch.delenv("LIVEKIT_AGENT_DEPLOYMENT")
    assert _deployment_tags(start_tags(settings, call)) == []


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("", "deployment:production"),
        ("   ", "deployment:production"),
        ("staging", "deployment:staging"),
        ("dev-xyz", "deployment:dev"),
        ("DEV-XYZ", "deployment:dev"),
        ("a b", None),
        ("x" * 80, None),
        ("../etc", None),
        ("dep:loy", None),
    ],
)
def test_deployment_tag_values(value: str | None, expected: str | None) -> None:
    assert deployment_tag(value) == expected


def test_no_personal_data_or_ids_in_tags() -> None:
    call = parse_metadata(make_metadata(), room_name=ROOM)
    tags = start_tags(make_settings(), call, deployment="production")
    tags += end_tags(CallState(outcome_logged=True, outcome="closed", tool_failures=2))
    joined = " ".join(tags)
    for value in (
        call.lead_id,
        call.call_id,
        call.phone_number,
        call.lead.firma,
        call.lead.ansprechpartner,
        ROOM,
    ):
        assert value and value not in joined


def test_end_tags_outcome_and_tools() -> None:
    assert end_tags(CallState()) == ["outcome:not_logged"]
    assert end_tags(CallState(outcome_logged=True, outcome="callback_agreed")) == [
        "outcome:callback_agreed"
    ]
    assert end_tags(CallState(tool_failures=1)) == ["outcome:not_logged", "tools:unavailable"]


def test_end_tags_ignore_unknown_outcome_text() -> None:
    """Nur bekannte Ergebnisse; freier Text (z. B. vom Modell) wird nie zum Tag."""
    state = CallState(outcome_logged=True, outcome="Firma XY, Herr Muster, 0301234")
    assert end_tags(state) == ["outcome:not_logged"]


def test_apply_tags_swallows_errors() -> None:
    apply_tags(make_ctx(tagger=BrokenTagger()), ["role:outbound"])
    apply_tags(SimpleNamespace(), ["role:outbound"])  # kein tagger


async def test_start_and_end_never_raise() -> None:
    call = parse_metadata(make_metadata(), room_name=ROOM)
    broken = make_ctx(tagger=BrokenTagger())
    tag_session_start(broken, make_settings(), call, CallState())
    await on_session_end(broken)
    no_job = SimpleNamespace()
    tag_session_start(no_job, make_settings(), call, CallState())
    await on_session_end(no_job)


async def test_end_hook_uses_state_of_this_job(monkeypatch) -> None:
    monkeypatch.delenv("LIVEKIT_AGENT_DEPLOYMENT", raising=False)
    call = parse_metadata(make_metadata(), room_name=ROOM)
    ctx = make_ctx()
    state = CallState()
    tag_session_start(ctx, make_settings(), call, state)
    # Ergebnis wird erst während des Gesprächs gesetzt; der Hook liest den Stand am Ende
    state.outcome_logged = True
    state.outcome = "no_interest"
    await on_session_end(ctx)
    assert ctx.tagger.tags[-1] == "outcome:no_interest"
    assert "role:outbound" in ctx.tagger.tags
    assert session_tags._STATES == {}
    # zweiter Aufruf oder fremder Job: nichts mehr zu taggen
    before = list(ctx.tagger.tags)
    await on_session_end(ctx)
    await on_session_end(make_ctx("AJ_OTHER"))
    assert ctx.tagger.tags == before


def test_hook_registered_on_rtc_session(monkeypatch) -> None:
    """Tags am Ende vor dem Upload: nur on_session_end läuft davor (SDK 1.8.13)."""
    from stepsales_agent.config import load_settings

    monkeypatch.setenv("STEPSALES_VARIANT", "gemini")
    monkeypatch.setenv("STEPSALES_WEB_TEST", "true")
    monkeypatch.delenv("LIVEKIT_SIP_OUTBOUND_TRUNK_ID", raising=False)
    server = main.build_server(load_settings())
    assert server._session_end_fnc is on_session_end
    assert server._entrypoint_fnc is main.entrypoint


def test_main_tags_both_paths() -> None:
    """Outbound und Inbound setzen Start-Tags samt Client (#313); das Modell hat keinen Zugriff."""
    call_src = inspect.getsource(main._run_call)
    inbound_src = inspect.getsource(main._run_inbound)
    assert "tag_session_start(ctx, settings, call, state, client=client)" in call_src
    assert "tag_session_start(ctx, settings, call, state, client=tools_client)" in inbound_src
    for module in MODEL_FACING_MODULES:
        assert _tag_access(module) == [], module


# Module, deren Code das Modell über Tools oder Prompt erreicht: kein Weg zu den Tags
MODEL_FACING_MODULES = ("sales_agent", "inbound", "prompts")
_TAG_NAMES = {"session_tags", "tagger", "apply_tags", "tag_session_start", "on_session_end"}


def _tag_access(module: str) -> list[str]:
    """Imports von session_tags und Zugriffe auf Tag-Namen im Syntaxbaum (nicht im Text)."""
    tree = ast.parse(inspect.getsource(importlib.import_module(f"stepsales_agent.{module}")))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            names = {node.module or ""} | {a.name for a in node.names}
            found += [f"import {n}" for n in names if n.split(".")[-1] in _TAG_NAMES]
        elif isinstance(node, ast.Import):
            found += [f"import {a.name}" for a in node.names if "session_tags" in a.name]
        elif isinstance(node, ast.Attribute) and node.attr in _TAG_NAMES:
            found.append(f".{node.attr}")
        elif isinstance(node, ast.Name) and node.id in _TAG_NAMES:
            found.append(node.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            # getattr(ctx, "tagger"), importlib.import_module("…session_tags") u. Ä.
            if node.value.split(".")[-1] in _TAG_NAMES:
                found.append(repr(node.value))
    return found


def test_tag_access_check_catches_imports_and_calls(monkeypatch) -> None:
    """Gegenprobe: die Prüfung oben schlägt an, wenn ein Modul doch an die Tags kommt."""
    fake = (
        "from .session_tags import apply_tags\n"
        "import stepsales_agent.session_tags as st\n"
        "def f(ctx):\n    ctx.tagger.add('x')\n    st.apply_tags(ctx, [])\n"
        "def g(ctx):\n    getattr(ctx, 'tagger')\n"
        "    importlib.import_module('stepsales_agent.session_tags')\n"
    )
    monkeypatch.setattr(inspect, "getsource", lambda _obj: fake)
    found = _tag_access("prompts")
    assert "import session_tags" in found
    assert "import apply_tags" in found
    assert "import stepsales_agent.session_tags" in found
    assert ".tagger" in found and ".apply_tags" in found
    assert "'tagger'" in found
    assert "'stepsales_agent.session_tags'" in found


def test_end_tags_campaign_only_when_valid() -> None:
    assert "campaign:TEST_KAMPAGNE_1" in end_tags(CallState(campaign_id="TEST_KAMPAGNE_1"))
    for bad in (None, "", "kaputt", "Firma XY"):
        assert not [t for t in end_tags(CallState(campaign_id=bad)) if t.startswith("campaign:")]


def test_one_failing_tag_does_not_drop_the_others() -> None:
    class FlakyTagger(FakeTagger):
        def add(self, tag: str, *, metadata: object = None) -> None:
            if tag == "test:true":
                raise RuntimeError("einzelner Tag kaputt")
            super().add(tag)

    ctx = make_ctx(tagger=FlakyTagger())
    apply_tags(ctx, ["role:outbound", "test:true", "deployment:production", "outcome:closed"])
    assert ctx.tagger.tags == ["role:outbound", "deployment:production", "outcome:closed"]
