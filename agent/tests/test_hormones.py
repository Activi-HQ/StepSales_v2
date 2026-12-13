"""Hormon-Modul (#360): Rechnung, Steuerung der Sprecherin, Schalter, Prompt, Tags, Anleitung.

Ohne Modell und ohne Netz. Alle Daten fiktiv.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest
from conftest import ROOM, make_metadata, make_settings

from stepsales_agent.call_context import hormones_flag, parse_metadata
from stepsales_agent.hormones import (
    BASELINE,
    DIRECTIVES,
    HINT_PREFIX,
    MAX_HINTS,
    PROFILES,
    SITUATIONS,
    HormoneController,
    HormoneState,
    advance,
    guide_tables,
)
from stepsales_agent.inbound import InboundAgent, InboundState
from stepsales_agent.prompts import backend_instructions, combined_instructions, voice_instructions
from stepsales_agent.sales_agent import CallState, SalesAgent
from stepsales_agent.session_tags import end_tags, start_tags
from stepsales_agent.web_test import FakeInboundClient, default_metadata

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "technik" / "08-hormone.md"


def run(*steps: tuple[str, str]) -> tuple[HormoneState, list[Any]]:
    state = HormoneState()
    results = [advance(state, s, i) for s, i in steps]  # type: ignore[arg-type]
    return state, results


# --- Rechnung: jede Lage einmal ab Gesprächsbeginn, Stärke „mittel“ ------------------------

EXPECTED_FROM_START = {
    "neutral": "standard",
    "interesse": "standard",
    "kaufsignal": "abschluss",
    "zeitdruck": "tempo",
    "einwand": "standard",
    "ablehnung": "standard",
    "gereizt": "deeskalation",
    "skepsis": "standard",
    "vertrauen": "waerme",
    "schlechte_nachricht": "anteilnahme",
    "endgueltiges_nein": "beenden",
}


def test_every_situation_has_an_expected_profile() -> None:
    assert set(EXPECTED_FROM_START) == set(SITUATIONS)


@pytest.mark.parametrize(("situation", "profile"), sorted(EXPECTED_FROM_START.items()))
def test_profile_from_start(situation: str, profile: str) -> None:
    state, (step,) = run((situation, "mittel"))
    assert step.profile == profile
    assert state.profile == profile
    # Hinweis nur bei Wechsel; „standard“ ist schon der Start
    assert (step.hint is not None) == (profile != "standard")


def test_values_stay_between_zero_and_one() -> None:
    state, _ = run(*[("gereizt", "hoch")] * 5, ("vertrauen", "hoch"))
    assert all(0.0 <= v <= 1.0 for v in state.levels.values())


def test_intensity_changes_the_result() -> None:
    assert run(("zeitdruck", "niedrig"))[0].profile == "standard"
    assert run(("zeitdruck", "mittel"))[0].profile == "tempo"
    assert run(("gereizt", "niedrig"))[0].profile == "standard"
    assert run(("gereizt", "hoch"))[0].profile == "deeskalation"


def test_interest_builds_up_to_closing() -> None:
    _, steps = run(("interesse", "mittel"), ("interesse", "mittel"))
    assert [s.profile for s in steps] == ["standard", "abschluss"]


def test_back_to_standard_after_calm_down() -> None:
    _, steps = run(("gereizt", "mittel"), ("neutral", "mittel"))
    assert [s.profile for s in steps] == ["deeskalation", "standard"]
    assert steps[1].hint == HINT_PREFIX + DIRECTIVES["standard"]


def test_decay_moves_towards_baseline() -> None:
    state, _ = run(("zeitdruck", "hoch"))
    before = state.levels["adrenalin"]
    advance(state, "neutral", "mittel")
    assert BASELINE["adrenalin"] < state.levels["adrenalin"] < before


def test_repeated_rejection_ends_the_call() -> None:
    _, steps = run(*[("ablehnung", "hoch")] * 3)
    assert [s.profile for s in steps] == ["standard", "standard", "beenden"]


@pytest.mark.parametrize("intensity", ["niedrig", "mittel", "hoch"])
def test_final_no_ends_at_any_intensity(intensity: str) -> None:
    state, (step,) = run(("endgueltiges_nein", intensity))
    assert step.profile == "beenden" and state.levels["gaba"] == 1.0


@pytest.mark.parametrize("first", ["schlechte_nachricht", "endgueltiges_nein"])
def test_terminal_profiles_stay(first: str) -> None:
    state, steps = run((first, "mittel"), ("kaufsignal", "hoch"), ("vertrauen", "hoch"))
    assert steps[0].hint is not None
    assert all(s.hint is None and not s.changed for s in steps[1:])
    assert state.profile == EXPECTED_FROM_START[first]


def test_bad_news_overrides_any_mood() -> None:
    state, steps = run(("kaufsignal", "hoch"), ("schlechte_nachricht", "niedrig"))
    assert steps[1].profile == "anteilnahme"
    assert state.levels["dopamin"] == 0.0


def test_hint_cap_keeps_the_profile_the_speaker_knows() -> None:
    state = HormoneState(hints_sent=MAX_HINTS)
    step = advance(state, "gereizt", "mittel")
    assert not step.changed and step.hint is None
    assert state.profile == "standard" and state.reached == []
    assert state.levels["cortisol"] == 0.6  # die Werte rechnen weiter
    assert advance(state, "schlechte_nachricht", "mittel").hint is not None


def test_bad_news_after_ending_still_brings_sympathy() -> None:
    state, steps = run(("endgueltiges_nein", "mittel"), ("schlechte_nachricht", "mittel"))
    assert [s.profile for s in steps] == ["beenden", "anteilnahme"]
    assert steps[1].hint == HINT_PREFIX + DIRECTIVES["anteilnahme"]
    # und danach bleibt es dabei
    assert advance(state, "schlechte_nachricht", "hoch").hint is None
    assert advance(state, "endgueltiges_nein", "hoch").profile == "anteilnahme"


def test_anger_accumulates_and_needs_more_calm() -> None:
    _, steps = run(("gereizt", "mittel"), ("neutral", "mittel"), ("gereizt", "mittel"))
    assert [s.profile for s in steps] == ["deeskalation", "standard", "deeskalation"]
    state, _ = run(
        ("gereizt", "mittel"), ("neutral", "mittel"), ("gereizt", "mittel"), ("neutral", "mittel")
    )
    assert state.profile == "deeskalation"


def test_unknown_situation_is_an_error_in_the_pure_function() -> None:
    with pytest.raises(ValueError):
        advance(HormoneState(), "panik", "mittel")  # type: ignore[arg-type]


def test_hints_are_short_enough() -> None:
    # 500 Tokens je Anhängen (GPT-Live); 1200 Zeichen liegen weit darunter
    assert all(len(HINT_PREFIX + d) < 1200 for d in DIRECTIVES.values())
    assert set(DIRECTIVES) == set(PROFILES)


# --- Steuerung der Sprecherin -----------------------------------------------------------


class FakeDuplex:
    def __init__(self) -> None:
        self.appended: list[str] = []

    def append_instructions(self, text: str) -> None:
        self.appended.append(text)


class DuplexAgent:
    def __init__(self) -> None:
        self.duplex_session = FakeDuplex()


class RealtimeAgent:
    """Ohne Duplex-Modell (Gemini): duplex_session wirft wie im SDK."""

    def __init__(self) -> None:
        self.instructions = "BASIS"
        self.updates: list[str] = []

    @property
    def duplex_session(self) -> Any:
        raise RuntimeError("no duplex session")

    async def update_instructions(self, text: str) -> None:
        self.updates.append(text)


async def test_duplex_gets_one_append_per_change() -> None:
    c = HormoneController()
    agent = DuplexAgent()
    c.bind(agent)
    r1 = await c.report("gereizt", "mittel")
    await c.report("gereizt", "niedrig")  # bleibt Deeskalation: kein neuer Hinweis
    await c.report("neutral", "mittel")
    assert r1 == {"notiert": True, "sagen": "nichts"}
    assert agent.duplex_session.appended == [
        HINT_PREFIX + DIRECTIVES["deeskalation"],
        HINT_PREFIX + DIRECTIVES["standard"],
    ]


async def test_without_duplex_the_hint_is_replaced_not_stacked() -> None:
    c = HormoneController()
    agent = RealtimeAgent()
    c.bind(agent)
    await c.report("zeitdruck", "mittel")
    agent.instructions = agent.updates[-1]  # das SDK übernimmt den neuen Text
    await c.report("neutral", "mittel")  # Zeitdruck klingt erst nach zwei Meldungen ab
    await c.report("neutral", "mittel")
    assert len(agent.updates) == 2
    assert agent.updates[1].startswith("BASIS\n\n# Aktueller Lage-Hinweis\n")
    assert DIRECTIVES["tempo"] not in agent.updates[1]
    assert agent.updates[1].count("Lage-Hinweis (") == 1


async def test_invalid_values_fall_back_and_failures_never_raise() -> None:
    class Broken:
        @property
        def duplex_session(self) -> Any:
            return self

        def append_instructions(self, text: str) -> None:
            raise RuntimeError("Verbindung weg")

    c = HormoneController()
    c.bind(Broken())
    assert await c.report("panik", "extrem") == {"notiert": True, "sagen": "nichts"}  # type: ignore[arg-type]
    assert c.state.profile == "standard"
    await c.report("gereizt", "hoch")  # Fehler beim Anhängen wird nur geloggt
    # nicht angekommen: Profil bleibt, was die Sprecherin kennt
    assert c.state.profile == "standard"
    assert c.state.hints_sent == 0 and c.state.reached == []


async def test_failed_hint_is_sent_again_on_the_next_report() -> None:
    class Flaky:
        def __init__(self) -> None:
            self.fail = True
            self.appended: list[str] = []

        @property
        def duplex_session(self) -> Any:
            return self

        def append_instructions(self, text: str) -> None:
            if self.fail:
                raise RuntimeError("Verbindung weg")
            self.appended.append(text)

    c = HormoneController()
    agent = Flaky()
    c.bind(agent)
    await c.report("gereizt", "mittel")
    assert agent.appended == [] and c.state.profile == "standard"
    agent.fail = False
    await c.report("gereizt", "mittel")  # Meldung wurde zurückgerechnet; jetzt kommt der Hinweis
    assert agent.appended == [HINT_PREFIX + DIRECTIVES["deeskalation"]]
    assert c.state.profile == "deeskalation" and c.state.reached == ["deeskalation"]


async def test_reason_is_not_kept(caplog: pytest.LogCaptureFixture) -> None:
    c = HormoneController()
    c.bind(DuplexAgent())
    tool = c.tool()
    caplog.set_level("DEBUG")
    await tool(None, situation="schlechte_nachricht", reason="Mutter ist gestern gestorben")
    assert "Mutter" not in caplog.text
    assert "Mutter" not in json.dumps(dataclasses.asdict(c.state))


# --- Schalter: Tool und Prompt nur mit eingeschaltetem Modul ----------------------------


def _tool_names(agent: Any) -> set[str]:
    return {t.id for t in agent.tools}


def test_tool_only_when_enabled() -> None:
    off = SalesAgent(instructions="x", tools_client=object(), state=CallState())  # type: ignore[arg-type]
    state = CallState()
    on = SalesAgent(
        instructions="x",
        tools_client=object(),  # type: ignore[arg-type]
        state=state,
        hormones=HormoneController(),
    )
    assert "update_hormones" not in _tool_names(off)
    assert _tool_names(on) == _tool_names(off) | {"update_hormones"}
    assert state.hormones is not None


def test_inbound_agent_passes_controller() -> None:
    agent = InboundAgent(
        instructions="",
        tools_client=object(),  # type: ignore[arg-type]
        inbound_client=object(),  # type: ignore[arg-type]
        state=CallState(),
        inbound=InboundState(),
        hormones=HormoneController(),
    )
    assert "update_hormones" in _tool_names(agent)


def test_metadata_flag() -> None:
    assert parse_metadata(make_metadata(), room_name=ROOM).hormones_enabled is False
    on = parse_metadata(make_metadata(hormones_enabled=True), room_name=ROOM)
    assert on.hormones_enabled is True
    bad = parse_metadata(make_metadata(hormones_enabled="true"), room_name=ROOM)
    assert bad.hormones_enabled is False
    assert any("hormones_enabled" in w for w in bad.context_warnings)
    assert hormones_flag(None) == (False, ())
    assert hormones_flag(1)[0] is False


def test_prompt_unchanged_when_off() -> None:
    s = make_settings()
    off = parse_metadata(make_metadata(), room_name=ROOM)
    explicit_off = parse_metadata(make_metadata(hormones_enabled=False), room_name=ROOM)
    assert voice_instructions(off, s) == voice_instructions(explicit_off, s)
    assert "# Gesprächslage" not in voice_instructions(off, s)
    # kein zusätzlicher Leerabsatz an der Stelle des Moduls (Graphify-Hinweis zu #361)
    assert "selbst auflegen will.\n\n# Kontext zu diesem Anruf" in voice_instructions(off, s)
    assert backend_instructions(s) == backend_instructions(s, hormones=False)
    assert "update_hormones" not in backend_instructions(s)
    assert "update_hormones" not in combined_instructions(off, make_settings("gemini"))


def test_prompt_sections_when_on() -> None:
    s = make_settings()
    on = parse_metadata(make_metadata(hormones_enabled=True), room_name=ROOM)
    voice = voice_instructions(on, s)
    assert "# Gesprächslage" in voice
    # vor dem Kontext-Block, damit Lead-Daten am Ende bleiben
    assert voice.index("# Gesprächslage") < voice.index("# Kontext zu diesem Anruf")
    backend = backend_instructions(s, hormones=True)
    assert "update_hormones" in backend
    for situation in SITUATIONS:
        assert f"- {situation}:" in backend
    assert "update_hormones" in combined_instructions(on, make_settings("gemini"))


def test_inbound_lookup_flag_not_passed_to_model() -> None:
    agent = InboundAgent(
        instructions="",
        tools_client=object(),  # type: ignore[arg-type]
        inbound_client=object(),  # type: ignore[arg-type]
        state=CallState(),
        inbound=InboundState(),
    )
    out = agent._after_lookup({"identified": False, "matches": [], "hormones_enabled": True})
    assert "hormones_enabled" not in out


async def test_web_test_switch() -> None:
    assert "hormones_enabled" not in json.loads(default_metadata(ROOM))
    assert json.loads(default_metadata(ROOM, hormones=True))["hormones_enabled"] is True
    lookup = await FakeInboundClient(call_id=ROOM, hormones=True).call("lookup_caller", {})
    assert lookup["hormones_enabled"] is True
    plain = await FakeInboundClient(call_id=ROOM).call("lookup_caller", {})
    assert "hormones_enabled" not in plain


# --- Session-Tags ---------------------------------------------------------------------


def test_tags() -> None:
    s = make_settings()
    off = parse_metadata(make_metadata(), room_name=ROOM)
    on = parse_metadata(make_metadata(hormones_enabled=True), room_name=ROOM)
    assert "hormones:on" not in start_tags(s, off, deployment=None)
    assert "hormones:on" in start_tags(s, on, deployment=None)

    state = CallState()
    assert not [t for t in end_tags(state) if t.startswith("hormone_profile:")]
    state.hormones = HormoneState()
    advance(state.hormones, "gereizt", "mittel")
    advance(state.hormones, "neutral", "mittel")
    advance(state.hormones, "gereizt", "mittel")
    assert [t for t in end_tags(state) if t.startswith("hormone_profile:")] == [
        "hormone_profile:deeskalation",
        "hormone_profile:standard",
    ]


# --- Anleitung ------------------------------------------------------------------------


def test_guide_contains_the_tables_from_code() -> None:
    text = GUIDE.read_text(encoding="utf-8")
    for table in guide_tables().strip().split("\n\n"):
        assert table in text, "docs/technik/08-hormone.md: Tabellen aus guide_tables() neu einfügen"
    assert HINT_PREFIX.strip() in text


def test_guide_examples_match_the_code() -> None:
    # Abschnitt 6 der Anleitung
    state, _ = run(("gereizt", "mittel"), ("neutral", "mittel"))
    assert round(state.levels["cortisol"], 2) == 0.48
    gaba = [round(run(*[("ablehnung", "hoch")] * n)[0].levels["gaba"], 2) for n in (1, 2, 3)]
    assert gaba == [0.47, 0.74, 0.92]
    assert run(("zeitdruck", "mittel"), ("neutral", "mittel"))[0].profile == "tempo"
    assert run(*[("zeitdruck", "mittel")], *[("neutral", "mittel")] * 2)[0].profile == "standard"
    state, _ = run(("kaufsignal", "mittel"))
    assert (state.levels["dopamin"], state.levels["cortisol"]) == (0.75, 0.1)


async def test_failed_sympathy_hint_keeps_no_selling_and_is_resent() -> None:
    class Flaky:
        def __init__(self) -> None:
            self.fail = True
            self.appended: list[str] = []

        @property
        def duplex_session(self) -> Any:
            return self

        def append_instructions(self, text: str) -> None:
            if self.fail:
                raise RuntimeError("Verbindung weg")
            self.appended.append(text)

    c = HormoneController()
    agent = Flaky()
    c.bind(agent)
    hint = HINT_PREFIX + DIRECTIVES["anteilnahme"]
    result = await c.report("schlechte_nachricht", "mittel")
    assert c.state.profile == "anteilnahme" and agent.appended == []
    # nicht angekommen: das entscheidende Modell bekommt den Hinweis im Tool-Ergebnis
    assert result["lage_hinweis"] == hint
    result = await c.report("neutral", "mittel")  # noch kaputt: bleibt Anteilnahme, kein Wechsel
    assert c.state.profile == "anteilnahme" and agent.appended == []
    assert result["lage_hinweis"] == hint
    agent.fail = False
    result = await c.report("vertrauen", "hoch")
    assert agent.appended == [hint]
    assert c.state.profile == "anteilnahme" and c.state.pending_hint is None
    assert "lage_hinweis" not in result


async def test_terminal_hint_is_retried_at_once() -> None:
    class OnceBroken:
        def __init__(self) -> None:
            self.calls = 0
            self.appended: list[str] = []

        @property
        def duplex_session(self) -> Any:
            return self

        def append_instructions(self, text: str) -> None:
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("kurz weg")
            self.appended.append(text)

    c = HormoneController()
    agent = OnceBroken()
    c.bind(agent)
    result = await c.report("endgueltiges_nein", "mittel")
    # zweiter Versuch in derselben Meldung, ohne auf eine weitere Meldung zu warten
    assert agent.appended == [HINT_PREFIX + DIRECTIVES["beenden"]]
    assert c.state.pending_hint is None and "lage_hinweis" not in result


async def test_failed_hint_rolls_back_levels_too() -> None:
    class Broken:
        @property
        def duplex_session(self) -> Any:
            return self

        def append_instructions(self, text: str) -> None:
            raise RuntimeError("Verbindung weg")

    c = HormoneController()
    c.bind(Broken())
    await c.report("vertrauen", "hoch")
    assert c.state.levels == BASELINE and c.state.profile == "standard"


async def test_reports_run_one_after_another() -> None:
    import asyncio

    class Slow:
        def __init__(self) -> None:
            self.instructions = "BASIS"
            self.calls = 0

        @property
        def duplex_session(self) -> Any:
            raise RuntimeError("no duplex session")

        async def update_instructions(self, text: str) -> None:
            self.calls += 1
            await asyncio.sleep(0.01)
            if self.calls == 1:
                raise RuntimeError("erster Versuch scheitert")

    c = HormoneController()
    c.bind(Slow())
    await asyncio.gather(c.report("gereizt", "mittel"), c.report("zeitdruck", "hoch"))
    # die erste Meldung scheitert und rechnet zurück; die zweite überschreibt sie nicht rückwärts
    assert c.state.profile == "tempo" and c.state.reached == ["tempo"]
    assert c.state.hints_sent == 1


def test_web_test_switch_decides_alone_outbound() -> None:
    import dataclasses as dc

    from stepsales_agent.main import web_test_hormones

    s = make_settings()
    on_meta = parse_metadata(make_metadata(hormones_enabled=True), room_name=ROOM)
    off_meta = parse_metadata(make_metadata(), room_name=ROOM)
    # Betrieb: Metadaten entscheiden
    assert web_test_hormones(on_meta, s).hormones_enabled is True
    web_off = dc.replace(s, web_test=True, web_test_hormones=False)
    web_on = dc.replace(s, web_test=True, web_test_hormones=True)
    assert web_test_hormones(on_meta, web_off).hormones_enabled is False
    assert web_test_hormones(off_meta, web_on).hormones_enabled is True
