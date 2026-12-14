"""Hormon-Modul (#360, ADR-0033): Gesprächslage als Zustand aus fünf Hormonwerten.

Optional und standardmäßig aus. Eingeschaltet wird es je Anruf über ``hormones_enabled`` in den
Dispatch-Metadaten (Outbound) bzw. in der Antwort von ``lookup_caller`` (Inbound); der Wert kommt
aus ``Config.hormones_enabled`` in Airtable.

Wer was entscheidet (Entscheidung Denis, 2026-12-13):
- Das **Backend-Modell** von GPT-Live entscheidet die Lage und meldet sie mit dem Tool
  ``update_hormones`` (Lage + Stärke).
- Der **Code** rechnet daraus die Hormonwerte (Tabellen unten), bestimmt das Profil und hängt
  bei einem Profilwechsel genau einen Hinweis an die Sprecherin an.

Warum Anhängen statt Ersetzen: Bei GPT-Live lassen sich die Anweisungen im Gespräch nicht ändern
(LiveKit-Doku „OpenAI GPT-Live“, Abschnitt „Voice and backend instructions“, gelesen 2026-12-13).
Erlaubt ist ``append_instructions`` mit höchstens 500 Tokens je Aufruf (Quelltext
``livekit-agents`` 1.8.13, ``llm/_realtime/gpt_live.py``). Jeder Hinweis sagt deshalb selbst, dass
er alle früheren ersetzt. Ohne Duplex-Modell (Gemini) ersetzt ``update_instructions`` den Hinweis.

Die Anleitung mit allen Lagen, Werten und Profilen steht in ``docs/technik/08-hormone.md``;
``guide_tables()`` erzeugt deren Tabellen, ein Test prüft die Übereinstimmung.

Datenschutz: Der Grund, den das Modell nennt, wird weder gespeichert noch geloggt (kann
Persönliches enthalten, z. B. einen Todesfall). Geloggt werden nur Lage und Profil.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, get_args

from livekit.agents import RunContext, function_tool
from livekit.agents.llm import FunctionTool

logger = logging.getLogger("stepsales.hormones")

Hormone = Literal["cortisol", "dopamin", "oxytocin", "adrenalin", "gaba"]
HORMONES: tuple[Hormone, ...] = get_args(Hormone)

Situation = Literal[
    "neutral",
    "interesse",
    "kaufsignal",
    "zeitdruck",
    "einwand",
    "ablehnung",
    "gereizt",
    "skepsis",
    "vertrauen",
    "schlechte_nachricht",
    "endgueltiges_nein",
]
SITUATIONS: tuple[Situation, ...] = get_args(Situation)

Intensity = Literal["niedrig", "mittel", "hoch"]
INTENSITIES: tuple[Intensity, ...] = get_args(Intensity)

Profile = Literal[
    "standard", "waerme", "abschluss", "tempo", "deeskalation", "beenden", "anteilnahme"
]
PROFILES: tuple[Profile, ...] = get_args(Profile)

# Was jedes Hormon im Gespräch bedeutet (für Anleitung und Prompt).
MEANING: dict[Hormone, str] = {
    "cortisol": "Anspannung, Vorsicht",
    "dopamin": "Momentum, Abschlussnähe",
    "oxytocin": "Beziehung, Wärme",
    "adrenalin": "Dringlichkeit, Zeitdruck",
    "gaba": "Zurückhaltung, Gespräch beenden",
}

# Grundwerte zu Gesprächsbeginn (0,0 bis 1,0).
BASELINE: dict[Hormone, float] = {
    "cortisol": 0.20,
    "dopamin": 0.40,
    "oxytocin": 0.40,
    "adrenalin": 0.20,
    "gaba": 0.10,
}

# Vor jeder Meldung rückt jeder Wert um diesen Anteil zum Grundwert zurück (Abklingen).
DECAY = 0.30

# Stärke der Lage: Faktor auf die Änderungen.
FACTOR: dict[Intensity, float] = {"niedrig": 0.5, "mittel": 1.0, "hoch": 1.5}

# Wann das Backend-Modell welche Lage meldet (Prompt und Anleitung).
SITUATION_TEXT: dict[Situation, str] = {
    "neutral": "normales Gespräch, keine besondere Lage (Werte klingen ab)",
    "interesse": "Person fragt nach oder erzählt vom eigenen Bedarf",
    "kaufsignal": "fragt nach Preis, Laufzeit, Ablauf oder Start, oder sagt zu",
    "zeitdruck": "hat keine Zeit, will es kurz, ist gleich weg",
    "einwand": "sachlicher Einwand: Preis, anderer Anbieter, Zeitpunkt, Zuständigkeit",
    "ablehnung": "wimmelt ab oder sagt „kein Bedarf“, aber nicht endgültig",
    "gereizt": "verärgert, macht Vorwürfe, ironisch, unterbricht wiederholt",
    "skepsis": "misstrauisch: fragt, ob KI, woher die Nummer, was mit den Daten passiert",
    "vertrauen": "freundlich, persönlich, lacht, erzählt etwas von sich",
    "schlechte_nachricht": (
        "nennt ein echtes Unglück: Todesfall, Unfall, schwere Krankheit, Notfall "
        "(nicht: schlechte Geschäftszahlen)"
    ),
    "endgueltiges_nein": "endgültig kein Interesse oder „nicht mehr anrufen“",
}

# Änderung der Werte je Lage bei Stärke „mittel“ (vor dem Faktor).
DELTAS: dict[Situation, dict[Hormone, float]] = {
    "neutral": {},
    "interesse": {"cortisol": -0.10, "dopamin": 0.20, "oxytocin": 0.05},
    "kaufsignal": {"cortisol": -0.10, "dopamin": 0.35},
    "zeitdruck": {"cortisol": 0.05, "adrenalin": 0.45},
    "einwand": {"cortisol": 0.15, "dopamin": -0.10},
    "ablehnung": {"cortisol": 0.10, "dopamin": -0.20, "gaba": 0.25},
    "gereizt": {"cortisol": 0.40, "dopamin": -0.20, "oxytocin": -0.10},
    "skepsis": {"cortisol": 0.20, "oxytocin": -0.05},
    "vertrauen": {"cortisol": -0.15, "oxytocin": 0.30},
    "schlechte_nachricht": {},  # setzt feste Werte, siehe GRIEF_LEVELS
    "endgueltiges_nein": {},  # setzt gaba fest auf 1,00, siehe advance
}

# Feste Werte bei einer schlechten Nachricht, unabhängig von Stärke und Vorgeschichte.
GRIEF_LEVELS: dict[Hormone, float] = {
    "cortisol": 0.30,
    "dopamin": 0.00,
    "oxytocin": 0.90,
    "adrenalin": 0.00,
    "gaba": 0.90,
}

# Profile in Prüfreihenfolge: das erste, dessen Bedingung passt, gilt.
# (Profil, Bedingung als Text für die Anleitung, Prüffunktion)
Levels = dict[Hormone, float]
PROFILE_RULES: tuple[tuple[Profile, str, Callable[[Levels], bool]], ...] = (
    ("beenden", "gaba ≥ 0,80", lambda v: v["gaba"] >= 0.80),
    ("deeskalation", "cortisol ≥ 0,60", lambda v: v["cortisol"] >= 0.60),
    ("tempo", "adrenalin ≥ 0,50", lambda v: v["adrenalin"] >= 0.50),
    (
        "abschluss",
        "dopamin ≥ 0,70 und cortisol < 0,40",
        lambda v: v["dopamin"] >= 0.70 and v["cortisol"] < 0.40,
    ),
    ("waerme", "oxytocin ≥ 0,65", lambda v: v["oxytocin"] >= 0.65),
    ("standard", "sonst", lambda v: True),
)

# Profile, die bis zum Gesprächsende bleiben.
TERMINAL: frozenset[Profile] = frozenset({"beenden", "anteilnahme"})

# Höchstzahl Hinweise je Gespräch, damit sich nichts ansammelt. Danach bleibt das zuletzt
# gemeldete Profil stehen (die Werte rechnen weiter). Endgültige Profile gehen immer.
MAX_HINTS = 8

HINT_PREFIX = "Lage-Hinweis (gilt ab jetzt und ersetzt alle früheren Lage-Hinweise): "

# Was die Sprecherin im jeweiligen Profil tut. Entwurf: Wortlaut gibt Denis frei (AGENTS.md §4).
DIRECTIVES: dict[Profile, str] = {
    "standard": (
        "Normale Lage. Sprich wieder wie im Abschnitt „Stimme und Sprechweise“ beschrieben und "
        "führe das Gespräch normal weiter."
    ),
    "waerme": (
        "Gute Gesprächsbasis. Etwas wärmer und persönlicher, nimm Bezug auf das, was die Person "
        "erzählt hat. Bleib bei der Sie-Form und beim Thema."
    ),
    "abschluss": (
        "Die Person ist interessiert. Werde konkret und führe zu genau einem nächsten Schritt: "
        "Angebot, Termin oder Abschluss. Keine neuen Themen, keinen Rabatt von dir aus."
    ),
    "tempo": (
        "Die Person hat wenig Zeit. Sag den Kern in einem Satz und biete einen Rückruf mit Tag "
        "und Uhrzeit an. Keine Erklärungen, keine Zusatzfragen."
    ),
    "deeskalation": (
        "Die Person ist verärgert oder misstrauisch. Sprich ruhiger und langsamer, erkenne den "
        "Ärger kurz an, ohne dich zu rechtfertigen. Nicht drängen und nicht knapper werden. Biete "
        "an, das Gespräch zu beenden oder später fortzusetzen."
    ),
    "beenden": (
        "Die Person möchte das Gespräch nicht. Nicht weiter verkaufen, nicht nachhaken, höflich "
        "verabschieden. Bei „nicht mehr anrufen“ gilt der Abschnitt „Ablehnung und Grenzen“. "
        "Dieser Hinweis bleibt bis zum Ende des Gesprächs."
    ),
    "anteilnahme": (
        "Die Person hat eine schlimme Nachricht genannt, zum Beispiel einen Todesfall, einen "
        "Unfall oder eine Krankheit. Ab jetzt kein Verkauf mehr, auch nicht später im Gespräch. "
        "Drück kurz und aufrichtig dein Mitgefühl aus und frag nicht nach Einzelheiten. Biete nur "
        "an, dich später zu melden, wenn die Person das möchte. Dann freundlich verabschieden, das "
        "Ergebnis speichern lassen und auflegen. Dieser Hinweis bleibt bis zum Ende des Gesprächs."
    ),
}


def _clamp(x: float) -> float:
    return round(min(1.0, max(0.0, x)), 4)


def profile_for(levels: Levels) -> Profile:
    for name, _text, check in PROFILE_RULES:
        if check(levels):
            return name
    return "standard"  # pragma: no cover - die letzte Regel passt immer


@dataclass
class HormoneState:
    levels: Levels = field(default_factory=lambda: dict(BASELINE))
    profile: Profile = "standard"
    hints_sent: int = 0
    # erreichte Profile in Reihenfolge, ohne Wiederholung (für Session-Tags)
    reached: list[Profile] = field(default_factory=list)
    # Hinweis eines endgültigen Profils, der noch nicht angekommen ist; wird erneut geschickt
    pending_hint: str | None = None

    @property
    def terminal(self) -> bool:
        return self.profile in TERMINAL


@dataclass(frozen=True)
class Step:
    """Ergebnis einer Meldung: neues Profil und ob ein Hinweis fällig ist."""

    profile: Profile
    changed: bool
    hint: str | None


def advance(state: HormoneState, situation: Situation, intensity: Intensity) -> Step:
    """Reine Rechnung: Abklingen, Änderung anwenden, Profil bestimmen. Ändert ``state``."""
    if situation not in DELTAS or intensity not in FACTOR:
        raise ValueError(f"unbekannte Lage oder Stärke: {situation}/{intensity}")
    # Anteilnahme ist das letzte Wort: sie gilt auch nach „beenden“ (Graphify-Fund zu PR #361)
    grief = situation == "schlechte_nachricht" and state.profile != "anteilnahme"
    if state.terminal and not grief:
        # endgültig: keine Werte mehr ändern, keinen Hinweis mehr schicken
        return Step(profile=state.profile, changed=False, hint=None)

    if grief:
        state.levels = dict(GRIEF_LEVELS)
        new: Profile = "anteilnahme"
    elif situation == "endgueltiges_nein":
        # endgültig unabhängig von der Stärke (Graphify-Fund zu #361)
        state.levels = {**state.levels, "gaba": 1.0}
        new = "beenden"
    else:
        factor = FACTOR[intensity]
        levels = {h: BASELINE[h] + (state.levels[h] - BASELINE[h]) * (1 - DECAY) for h in HORMONES}
        for h, d in DELTAS[situation].items():
            levels[h] = levels[h] + d * factor
        state.levels = {h: _clamp(v) for h, v in levels.items()}
        new = profile_for(state.levels)

    if new == state.profile:
        return Step(profile=new, changed=False, hint=None)
    if new not in TERMINAL and state.hints_sent >= MAX_HINTS:
        # Obergrenze: Profil bleibt, was die Sprecherin zuletzt gehört hat (Graphify-Fund zu #361)
        logger.info("hormone hint cap reached", extra={"profile": new})
        return Step(profile=state.profile, changed=False, hint=None)
    state.profile = new
    if new not in state.reached:
        state.reached.append(new)
    state.hints_sent += 1
    return Step(profile=new, changed=True, hint=HINT_PREFIX + DIRECTIVES[new])


class HormoneController:
    """Verbindet Tool, Zustand und Sprecherin. Ein Controller je Gespräch."""

    def __init__(self) -> None:
        self.state = HormoneState()
        self._agent: Any = None
        self._base_instructions: str | None = None
        # Meldungen nacheinander, damit eine Rücknahme nie eine spätere Meldung überschreibt
        self._lock = asyncio.Lock()

    def bind(self, agent: Any) -> None:
        self._agent = agent

    def tool(self) -> FunctionTool:
        controller = self

        async def update_hormones(
            context: RunContext,
            situation: Situation,
            intensity: Intensity = "mittel",
            reason: str = "",
        ) -> dict[str, Any]:
            """Meldet die aktuelle Gesprächslage. Du entscheidest die Lage aus dem Gesagten.

            Args:
                situation: Die eine Lage, die das zuletzt Gesagte am besten beschreibt.
                intensity: Wie deutlich die Person es zeigt.
                reason: Ein kurzer Satz, woran du die Lage erkennst. Wird nicht gespeichert.
            """
            return await controller.report(situation, intensity)

        return function_tool(update_hormones, name="update_hormones")

    async def report(self, situation: Situation, intensity: Intensity) -> dict[str, Any]:
        if situation not in DELTAS:
            situation = "neutral"
        if intensity not in FACTOR:
            intensity = "mittel"
        async with self._lock:
            await self._report(situation, intensity)
            pending = self.state.pending_hint
        # bewusst ohne Inhalt: die Sprecherin soll dazu nichts sagen
        result: dict[str, Any] = {"notiert": True, "sagen": "nichts"}
        if pending:
            # Hinweis eines endgültigen Profils kam nicht an: das entscheidende Modell bekommt
            # ihn direkt im Tool-Ergebnis und hält sich daran (Graphify-Fund zu #361)
            result["lage_hinweis"] = pending
        return result

    async def _report(self, situation: Situation, intensity: Intensity) -> None:
        state = self.state
        # ein noch nicht angekommener Hinweis eines endgültigen Profils zuerst
        if state.pending_hint and await self._send(state.pending_hint):
            state.pending_hint = None
        before = (state.profile, state.hints_sent, list(state.reached), dict(state.levels))
        step = advance(state, situation, intensity)
        logger.info(
            "hormone update",
            extra={"situation": situation, "intensity": intensity, "profile": step.profile},
        )
        if not step.hint or await self._send(step.hint):
            if step.hint:
                state.pending_hint = None
            return
        if step.profile in TERMINAL:
            # endgültig bleibt endgültig: sofort ein zweiter Versuch; klappt der nicht, bei der
            # nächsten Meldung erneut schicken und im Tool-Ergebnis mitgeben (Graphify-Fund zu #361)
            state.pending_hint = None if await self._send(step.hint) else step.hint
            return
        # nicht angekommen: ganz zurück, damit die nächste Meldung neu rechnet und den
        # Hinweis erneut schickt (Graphify-Fund zu #361)
        state.profile, state.hints_sent, state.reached[:], state.levels = before

    async def _send(self, hint: str) -> bool:
        """Schickt den Hinweis; ``False``, wenn er nicht angekommen ist."""
        agent = self._agent
        if agent is None:
            logger.warning("hormone hint dropped: no agent bound")
            return False
        try:
            duplex = agent.duplex_session
        except RuntimeError:
            duplex = None
        try:
            if duplex is not None:
                duplex.append_instructions(hint)
                return True
            # ohne Duplex-Modell (Gemini): Basis + aktueller Hinweis, ersetzt den vorigen
            if self._base_instructions is None:
                self._base_instructions = str(agent.instructions)
            await agent.update_instructions(
                f"{self._base_instructions}\n\n# Aktueller Lage-Hinweis\n{hint}"
            )
        except Exception:  # noqa: BLE001 - ein Hinweis darf nie das Gespräch abbrechen
            logger.warning("hormone hint failed", exc_info=True)
            return False
        return True


def _num(x: float) -> str:
    return f"{x:+.2f}".replace(".", ",") if x else "–"


def guide_tables() -> str:
    """Tabellen für ``docs/technik/08-hormone.md`` (Test prüft, dass die Doku sie enthält)."""
    head = "| Lage | Wann melden | " + " | ".join(HORMONES) + " |"
    sep = "| --- | --- | " + " | ".join("---" for _ in HORMONES) + " |"
    rows = []
    for s in SITUATIONS:
        if s == "schlechte_nachricht":
            vals = [f"={GRIEF_LEVELS[h]:.2f}".replace(".", ",") for h in HORMONES]
        elif s == "endgueltiges_nein":
            vals = ["=1,00" if h == "gaba" else "–" for h in HORMONES]
        else:
            vals = [_num(DELTAS[s].get(h, 0.0)) for h in HORMONES]
        rows.append(f"| `{s}` | {SITUATION_TEXT[s]} | " + " | ".join(vals) + " |")
    deltas = "\n".join([head, sep, *rows])

    base = "\n".join(
        [
            "| Hormon | Bedeutung | Grundwert |",
            "| --- | --- | --- |",
            *[f"| `{h}` | {MEANING[h]} | {BASELINE[h]:.2f} |".replace(".", ",") for h in HORMONES],
        ]
    )

    prof = [
        "| Reihenfolge | Profil | Bedingung | Hinweis an die Sprecherin |",
        "| --- | --- | --- | --- |",
        f"| 0 | `anteilnahme` | Lage `schlechte_nachricht` | {DIRECTIVES['anteilnahme']} |",
    ]
    for i, (name, text, _check) in enumerate(PROFILE_RULES, start=1):
        prof.append(f"| {i} | `{name}` | {text} | {DIRECTIVES[name]} |")
    profiles = "\n".join(prof)
    return f"{base}\n\n{deltas}\n\n{profiles}\n"


# Prompt-Zusätze, nur bei eingeschaltetem Modul. Entwurf: Wortlaut gibt Denis frei.
VOICE_SECTION = """
# Gesprächslage
- Ändert sich die Lage deutlich, lass sie melden, ohne etwas dazu zu sagen: Interesse oder
  Kaufsignal, Zeitdruck, Einwand, Ablehnung, Ärger oder Misstrauen, persönliche Nähe, eine
  schlimme Nachricht (Todesfall, Unfall, Krankheit) oder ein endgültiges Nein.
- Bei einer schlimmen Nachricht reagierst du sofort mit kurzem, aufrichtigem Mitgefühl und
  verkaufst nicht weiter, auch bevor ein Hinweis kommt.
- Während des Gesprächs kommen Lage-Hinweise. Folge immer dem neuesten; er ersetzt alle früheren.
  Die Pflichtregeln (KI-Offenlegung, E-Mail bestätigen, „nicht mehr anrufen“) gelten immer.
- Lage-Hinweise und das Melden der Lage sprichst du nie aus.
"""


def backend_section() -> str:
    lines = "\n".join(f"  - {s}: {SITUATION_TEXT[s]}" for s in SITUATIONS)
    return f"""
Gesprächslage:
- update_hormones: Du entscheidest die Lage. Ruf es auf, wenn die Gesprächsagentin die Lage
  melden lässt, und bei jeder anderen Aufgabe zusätzlich, wenn sich die Lage seit der letzten
  Meldung geändert hat.
- Wähle genau eine Lage für das zuletzt Gesagte, im Zweifel neutral:
{lines}
- intensity: niedrig, mittel oder hoch, je nachdem, wie deutlich die Person es zeigt.
- Nur das Gesagte zählt. Schließ nicht aus der Stimme auf Gefühle.
- Nach update_hormones gibst du kein Ergebnis zum Vorlesen zurück; die Gesprächsagentin sagt
  dazu nichts.
"""
