"""Session Tags in LiveKit (#327) und Kennzahlen zur Gesprächsqualität (#313).

API gelesen am Quelltext von ``livekit-agents`` 1.8.13 (Version aus ``uv.lock``):
``JobContext.tagger`` (``observability.Tagger``) mit ``add(tag)``; die Tags gehen mit dem
Session-Bericht an LiveKit Cloud. ``JobContext.make_session_report()`` liefert den Bericht
im Prozess (``SessionReport`` mit ``room_id`` und ``chat_history``). ``ipc/job_proc_lazy_main.py``
ruft den Hook ``on_session_end`` aus ``AgentServer.rtc_session`` vor dem Hochladen des Berichts
auf, die Shutdown-Callbacks erst danach. Tags und Qualitätsmeldung setzt deshalb
``on_session_end``; der Tools-Client ist dort noch offen und wird erst in ``on_shutdown``
geschlossen.

Regeln:
- Werte kommen nur aus geprüftem Code-Zustand (Settings, CallContext, Campaign, CallState),
  nie als freier Text vom Modell. Das Ergebnis aus ``log_call_outcome`` ist ein festes
  Literal und wird hier noch einmal gegen die erlaubte Liste geprüft.
- Keine Namen, Nummern, Adressen, Lead- oder Anruf-IDs; die Qualitätsmeldung enthält nur
  Zahlen und die LiveKit-Session-ID (``call_quality.py``), nie das Transkript.
- Ein Fehler beim Taggen oder Melden bricht nie ein Gespräch ab: alles wird geloggt und
  verschluckt.
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from typing import Any, get_args

from .call_context import CallContext, CallType
from .call_quality import report_call_quality
from .campaign import CAMPAIGN_ID
from .config import Settings
from .hormones import PROFILES
from .sales_agent import CallState, Outcome

logger = logging.getLogger("stepsales.session_tags")

NOT_LOGGED = "not_logged"
ALLOWED_OUTCOMES = frozenset(get_args(Outcome))
ALLOWED_CALL_TYPES = frozenset(get_args(CallType))
# Deployment-Name klein, ohne Sonderzeichen
_DEPLOYMENT = re.compile(r"^[a-z0-9][a-z0-9._-]{0,62}$")
DEPLOYMENT_ENV = "LIVEKIT_AGENT_DEPLOYMENT"
# Werte laut LiveKit-Doku (Server options, Non-production deployments), gelesen in der Sitzung
# von Denis am 2026-12-10 (Kommentar in PR #330): Produktion = leere Zeichenkette, anderes
# Deployment = sein Name, ``lk agent dev`` = zufällige ``dev-``-ID, sonst nicht gesetzt.
DEV_PREFIX = "dev-"
_FROM_ENV = object()


@dataclass
class _SessionEnd:
    """Was der Hook am Ende braucht: Code-Zustand und den noch offenen Tools-Client."""

    state: CallState
    client: Any | None = None


# Zustand je Job für den Hook am Ende. Ein Job-Prozess bedient einen Job; pop beim Ende.
_STATES: dict[str, _SessionEnd] = {}


def deployment_tag(value: str | None) -> str | None:
    """Tag für ``LIVEKIT_AGENT_DEPLOYMENT``: fehlt → keiner, leer → Produktion, ``dev-…`` → dev."""
    if value is None:
        return None
    name = value.strip().lower()
    if not name:
        return "deployment:production"
    if name.startswith(DEV_PREFIX):
        # je Lauf eine zufällige ID: zusammenfassen, sonst entsteht pro Lauf ein eigener Tag
        return "deployment:dev"
    if _DEPLOYMENT.match(name):
        return f"deployment:{name}"
    return None


def start_tags(
    settings: Settings, call: CallContext, *, deployment: str | None | object = _FROM_ENV
) -> list[str]:
    """Tags beim Start: Rolle, Test, Gesprächsart, Kampagne, Hormon-Modul, Deployment."""
    tags = [f"role:{settings.role}"]
    if call.test or settings.web_test:
        tags.append("test:true")
    if call.call_type in ALLOWED_CALL_TYPES:
        tags.append(f"call_type:{call.call_type}")
    if call.campaign is not None and CAMPAIGN_ID.match(call.campaign.id):
        tags.append(f"campaign:{call.campaign.id}")
    if call.hormones_enabled:
        tags.append("hormones:on")
    raw = os.environ.get(DEPLOYMENT_ENV) if deployment is _FROM_ENV else deployment
    dep = deployment_tag(raw if isinstance(raw, str) else None)
    if dep:
        tags.append(dep)
    return tags


def end_tags(state: CallState) -> list[str]:
    """Tags am Ende: Ergebnis, Tool-Ausfall, Inbound-Kampagne, Hormon-Profile."""
    if state.outcome_logged and state.outcome in ALLOWED_OUTCOMES:
        tags = [f"outcome:{state.outcome}"]
    else:
        tags = [f"outcome:{NOT_LOGGED}"]
    if state.tool_failures > 0:
        tags.append("tools:unavailable")
    if state.campaign_id and CAMPAIGN_ID.match(state.campaign_id):
        # Inbound: Kampagne erst nach der Zuordnung bekannt (geprüft mit parse_campaign)
        tags.append(f"campaign:{state.campaign_id}")
    if state.hormones is not None:
        # #360: erreichte Profile des Hormon-Moduls, nur bekannte Namen
        tags.extend(f"hormone_profile:{p}" for p in state.hormones.reached if p in PROFILES)
    return tags


def apply_tags(ctx: Any, tags: list[str]) -> None:
    """Setzt Tags am Tagger des Jobs, jeden einzeln: ein Fehler kostet nur diesen Tag.

    Fehler werden geloggt, nie weitergereicht."""
    try:
        tagger = ctx.tagger
    except Exception:  # noqa: BLE001 - Tags dürfen kein Gespräch abbrechen
        logger.warning("session tagger unavailable", exc_info=True)
        return
    for tag in tags:
        try:
            tagger.add(tag)
        except Exception:  # noqa: BLE001 - Tags dürfen kein Gespräch abbrechen
            logger.warning("session tag failed: %s", tag, exc_info=True)


def tag_session_start(
    ctx: Any,
    settings: Settings,
    call: CallContext,
    state: CallState,
    *,
    client: Any | None = None,
) -> None:
    """Start-Tags setzen und Zustand samt Client für den Hook am Ende merken."""
    try:
        _STATES[_job_key(ctx)] = _SessionEnd(state=state, client=client)
        apply_tags(ctx, start_tags(settings, call))
    except Exception:  # noqa: BLE001 - Tags dürfen kein Gespräch abbrechen
        logger.warning("session start tags failed", exc_info=True)


async def on_session_end(ctx: Any) -> None:
    """Hook für ``AgentServer.rtc_session``: Tags und Kennzahlen vor dem Bericht-Upload.

    Der Tools-Client ist hier noch offen (geschlossen wird er in ``on_shutdown``). Scheitert
    die Qualitätsmeldung, laufen Tags und Gesprächsende trotzdem weiter.
    """
    record: _SessionEnd | None = None
    try:
        record = _STATES.pop(_job_key(ctx), None)
        if record is None:
            return
        apply_tags(ctx, end_tags(record.state))
    except Exception:  # noqa: BLE001 - Tags dürfen kein Gespräch abbrechen
        logger.warning("session end tags failed", exc_info=True)
        if record is None:
            return
    try:
        await report_call_quality(ctx, record.state, record.client)
    except Exception:  # noqa: BLE001 - Qualitätsmeldung darf kein Gespräch abbrechen
        logger.warning("session end quality report failed", exc_info=True)


def _job_key(ctx: Any) -> str:
    return str(ctx.job.id)
