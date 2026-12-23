"""Zählt Airtable-Aufrufe je Workflow-Lauf aus den Workflow-Quellen und rechnet sie hoch (#226).

Gelesen wird nur ``n8n/workflows/src/*.ts``. Kein Aufruf gegen n8n oder Airtable.

Drei Arten von Zahlen, im Dokument ``docs/runbooks/airtable-api-verbrauch.md`` so gekennzeichnet:

* **gezählt**: steht im Quelltext (Nodes, Operation, ``returnAll``, ``executeOnce``, Cron,
  Anrufzeiten im „Gate“). ``parse()`` liest das bei jedem Lauf neu.
* **belegt**: Regel aus der Doku von Airtable bzw. aus dem Quelltext des n8n-Airtable-Nodes
  (Lesen: eine Anfrage je 100 Datensätze; Schreiben: eine Anfrage je Eintrag). Steht in
  ``step_requests()``.
* **Annahme**: Mengen, die erst der Betrieb zeigt (Anrufe je Tag, Tool-Aufrufe je Gespräch).
  Sie stehen in ``Assumptions`` und nirgends sonst.

Welche Nodes auf welchem Weg laufen, steht in ``PATHS``. Das ist von Hand aus den Verbindungen am
Ende jeder Workflow-Datei gelesen; ``test_airtable_calls.py`` schlägt fehl, wenn ein Airtable-Node
dazukommt oder wegfällt und ``PATHS`` nicht nachgezogen wurde.

Tabellen neu ausgeben (im Ordner ``agent/``): ``uv run python tests/airtable_calls.py``.
In das Dokument schreiben: ``uv run python tests/airtable_calls.py --write``.
"""

from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "n8n" / "workflows" / "src"
DOC = ROOT / "docs" / "runbooks" / "airtable-api-verbrauch.md"
DASHBOARD_AIRTABLE = ROOT / "dashboard" / "src" / "airtable.ts"
BEGIN = "<!-- airtable-calls:begin (erzeugt von agent/tests/airtable_calls.py, nicht von Hand) -->"
END = "<!-- airtable-calls:end -->"

AIRTABLE_TYPE = "n8n-nodes-base.airtable"
HTTP_TYPE = "n8n-nodes-base.httpRequest"
SUB_TYPE = "n8n-nodes-base.executeWorkflow"
TRIGGER_TYPES = {
    "n8n-nodes-base.scheduleTrigger": "Zeitplan",
    "n8n-nodes-base.webhook": "Webhook",
    "n8n-nodes-base.formTrigger": "Formular",
    "n8n-nodes-base.executeWorkflowTrigger": "Sub-Workflow",
    "n8n-nodes-base.errorTrigger": "Fehler",
    "n8n-nodes-base.manualTrigger": "manuell",
}
READ_OPS = {"search", "get"}
WORKDAYS = frozenset({1, 2, 3, 4, 5})  # Montag bis Freitag
# Airtable liefert höchstens 100 Datensätze je Anfrage; der n8n-Node setzt pageSize = 100.
PAGE_SIZE = 100
# Team-Tarif, je Workspace und Kalendermonat; je Base und Sekunde (Quellen im Dokument).
MONTHLY_LIMIT = 100_000
RATE_LIMIT_PER_SECOND = 5
# In n8n aktiv laut n8n/workflows/README.md (Stand des Repos, nicht in n8n nachgesehen).
ACTIVE_TODAY = ("alert.ts", "tagesbericht.ts", "inbound.ts")
VORSCHLAG_KEY = "Vorschlag umsetzen (Annahme: täglich warten Vorschläge, 8 Änderungen im Monat)"

_NODE_START = re.compile(r"^const (\w+) = (node|trigger)\(\{\s*\n\s*type: '([^']+)'", re.M)
_TABLE_CONST = re.compile(r"^const (T_\w+) = \{[^\n]*cachedResultName: '([^']+)'", re.M)
# Die Konstante darf über mehrere Zeilen gehen (``fuColumns`` in „Mail senden“); sie endet am ``;``.
_MATCH_CONST = re.compile(r"^const (\w+) = \{[^;]*?matchingColumns: \[([^\]]*)\]", re.M)
_WF_CONST = re.compile(r"^const (\w+_WF) = \{[^\n]*cachedResultName: 'StepSales – ([^']+)'", re.M)


# ---------------------------------------------------------------------------------------------
# 1. Quelltext lesen
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class AirtableNode:
    """Ein Airtable-Node, wie er im Quelltext steht."""

    name: str
    operation: str
    table: str
    return_all: bool
    limit: int | None
    execute_once: bool
    always_output: bool
    filtered: bool
    match_on_id: bool | None  # None: Operation ohne Abgleichspalte (search, get, create)


@dataclass(frozen=True)
class Trigger:
    name: str
    kind: str
    cron: str | None


@dataclass(frozen=True)
class HttpAirtable:
    """HTTP-Request-Node, der direkt gegen Airtable geht (Anhang hochladen)."""

    name: str


@dataclass(frozen=True)
class SubCall:
    name: str
    target: str  # Name des aufgerufenen Workflows, z. B. „Mail senden“
    mode: str  # once | each
    waits: bool


@dataclass
class Workflow:
    file: str
    title: str
    airtable: list[AirtableNode] = field(default_factory=list)
    triggers: list[Trigger] = field(default_factory=list)
    http_airtable: list[HttpAirtable] = field(default_factory=list)
    sub_calls: list[SubCall] = field(default_factory=list)

    def node(self, name: str) -> AirtableNode:
        for n in self.airtable:
            if n.name == name:
                return n
        raise KeyError(f"{self.file}: Airtable-Node {name!r} fehlt")


def _blocks(text: str) -> list[tuple[str, str]]:
    """(Typ, Quelltext des Blocks) für jeden ``node({…})`` und ``trigger({…})``."""
    starts = list(_NODE_START.finditer(text))
    out = []
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        # Der Block endet vor der nächsten Deklaration auf oberster Ebene.
        nxt = re.search(r"^(?:const |export default )", text[m.end() : end], re.M)
        block = text[m.start() : m.end() + nxt.start()] if nxt else text[m.start() : end]
        out.append((m.group(3), block))
    return out


def _name(block: str) -> str:
    m = re.search(r"\bname: '([^']+)'", block)
    if not m:
        raise AssertionError(f"Node ohne Namen: {block[:80]!r}")
    return m.group(1)


def _airtable_node(
    block: str, tables: dict[str, str], match_consts: dict[str, str]
) -> AirtableNode:
    params = block[block.index("parameters:") :]
    op = re.search(r"operation: '(\w+)'", params)
    if not op:
        raise AssertionError(f"Airtable-Node ohne Operation: {_name(block)}")
    table = re.search(r"\btable: (\w+)", params)
    ra = re.search(r"returnAll: (true|false)", params)
    limit = re.search(r"\blimit: (\d+)", params)
    match_on_id: bool | None = None
    if op.group(1) in {"update", "upsert"}:
        inline = re.search(r"matchingColumns: \[([^\]]*)\]", params)
        const = re.search(r"\bcolumns: (\w+)", params)
        cols = inline.group(1) if inline else match_consts.get(const.group(1) if const else "", "")
        if not cols:
            raise AssertionError(f"Abgleichspalte nicht gefunden: {_name(block)}")
        match_on_id = "'id'" in cols
    return AirtableNode(
        name=_name(block),
        operation=op.group(1),
        table=tables.get(table.group(1), table.group(1)) if table else "?",
        # Ohne Angabe gilt der Standard des Nodes: alle Treffer (search.operation.ts, default true).
        return_all=(ra.group(1) == "true") if ra else op.group(1) == "search",
        limit=int(limit.group(1)) if limit else None,
        execute_once="executeOnce: true" in block,
        always_output="alwaysOutputData: true" in block,
        filtered="filterByFormula" in params,
        match_on_id=match_on_id,
    )


def parse(filename: str) -> Workflow:
    text = (SRC_DIR / filename).read_text(encoding="utf-8")
    title = re.search(r"^export default workflow\('[^']+', '([^']+)'\)", text, re.M)
    if not title:
        raise AssertionError(f"{filename}: kein ``export default workflow(…)``")
    tables = dict(_TABLE_CONST.findall(text))
    match_consts = dict(_MATCH_CONST.findall(text))
    targets = dict(_WF_CONST.findall(text))
    wf = Workflow(file=filename, title=title.group(1).removeprefix("StepSales – "))
    for typ, block in _blocks(text):
        if typ in TRIGGER_TYPES:
            cron = re.search(r"field: 'cronExpression', expression: '([^']+)'", block)
            wf.triggers.append(
                Trigger(_name(block), TRIGGER_TYPES[typ], cron.group(1) if cron else None)
            )
        elif typ == AIRTABLE_TYPE:
            wf.airtable.append(_airtable_node(block, tables, match_consts))
        elif typ == HTTP_TYPE:
            # Fest eingetragene Airtable-Adresse oder Airtable-Credential an einem HTTP-Node.
            if "airtable.com" in block or "nodeCredentialType: 'airtableTokenApi'" in block:
                wf.http_airtable.append(HttpAirtable(_name(block)))
        elif typ == SUB_TYPE:
            target = re.search(r"workflowId: (\w+)", block)
            mode = re.search(r"mode: '(once|each)'", block)
            waits = re.search(r"waitForSubWorkflow: (true|false)", block)
            wf.sub_calls.append(
                SubCall(
                    _name(block),
                    targets.get(target.group(1), "?") if target else "?",
                    mode.group(1) if mode else "once",
                    not waits or waits.group(1) == "true",
                )
            )
    return wf


def workflow_files() -> list[str]:
    return sorted(p.name for p in SRC_DIR.glob("*.ts"))


_CACHE: dict[str, Workflow] = {}


def workflow(filename: str) -> Workflow:
    if filename not in _CACHE:
        _CACHE[filename] = parse(filename)
    return _CACHE[filename]


# ---------------------------------------------------------------------------------------------
# 2. Zeitpläne
# ---------------------------------------------------------------------------------------------


def _cron_field(expr: str, lo: int, hi: int) -> set[int]:
    out: set[int] = set()
    for part in expr.split(","):
        step = 1
        if "/" in part:
            part, raw = part.split("/")
            step = int(raw)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = (int(x) for x in part.split("-"))
        else:
            a = b = int(part)
        if not (lo <= a <= b <= hi):
            raise ValueError(f"Cron-Feld außerhalb {lo}–{hi}: {expr!r}")
        out.update(range(a, b + 1, step))
    return out


@dataclass(frozen=True)
class Schedule:
    """Zeitpunkte eines Cron-Ausdrucks (fünf Felder; Tag des Monats und Monat müssen ``*`` sein)."""

    minutes: frozenset[int]
    hours: frozenset[int]
    weekdays: frozenset[int]  # 1 = Montag … 7 = Sonntag

    @classmethod
    def of(cls, expr: str) -> Schedule:
        parts = expr.split()
        if len(parts) != 5 or parts[2] != "*" or parts[3] != "*":
            raise ValueError(f"Cron-Ausdruck nicht unterstützt: {expr!r}")
        dow = {7 if d == 0 else d for d in _cron_field(parts[4], 0, 7)}
        # Arbeitstage werden nicht einzeln gezählt (ein Monat hat nicht von jedem gleich viele).
        # Ein Zeitplan nur für einzelne Tage aus Mo–Fr ließe sich so nicht rechnen: lieber Abbruch
        # als eine stille Null.
        if dow & WORKDAYS not in (frozenset(), WORKDAYS):
            raise ValueError(f"Cron-Ausdruck nicht unterstützt (nur Teil von Mo–Fr): {expr!r}")
        return cls(
            frozenset(_cron_field(parts[0], 0, 59)),
            frozenset(_cron_field(parts[1], 0, 23)),
            frozenset(dow),
        )

    def runs_on(self, weekday: int) -> int:
        return len(self.minutes) * len(self.hours) if weekday in self.weekdays else 0

    @property
    def per_workday(self) -> int:
        """Läufe an einem Tag Montag bis Freitag (``of`` lässt nur alle fünf oder keinen zu)."""
        return self.runs_on(1)

    @property
    def per_saturday(self) -> int:
        return self.runs_on(6)

    @property
    def per_sunday(self) -> int:
        return self.runs_on(7)

    def per_month(self, workdays: int, saturdays: int, sundays: int) -> int:
        """Läufe je Monat. Samstag und Sonntag getrennt: ein Zeitplan kann nur einen nennen."""
        return (
            workdays * self.per_workday + saturdays * self.per_saturday + sundays * self.per_sunday
        )

    def between(self, start_minute: int, end_minute: int) -> int:
        """Läufe je Tag mit Startzeit im Bereich [start, end], in Minuten seit Mitternacht."""
        return sum(
            1 for h in self.hours for m in self.minutes if start_minute <= h * 60 + m <= end_minute
        )


def cron_triggers(files: list[str] | None = None) -> list[tuple[str, str]]:
    """(Datei, Cron-Ausdruck) für jeden Zeitplan-Trigger; eine Datei kann mehrere haben."""
    return [
        (f, t.cron)
        for f in (files if files is not None else workflow_files())
        for t in parse(f).triggers
        if t.cron
    ]


def cron_of(filename: str) -> Schedule:
    crons = [t.cron for t in workflow(filename).triggers if t.cron]
    if len(crons) != 1:
        raise AssertionError(f"{filename}: genau ein Zeitplan erwartet, gefunden {crons}")
    return Schedule.of(crons[0])


def call_window() -> tuple[int, int]:
    """Anrufzeit aus dem „Gate“ des Dispatchers: (Beginn, letzter Start) in Minuten.

    Standardwerte im Code, gleich den Startwerten in ``airtable/schema.md`` (09:00 / 17:00).
    """
    text = (SRC_DIR / "dispatcher.ts").read_text(encoding="utf-8")
    start = re.search(r"hm\(cfg\.call_window_start, '(\d\d):(\d\d)'\)", text)
    end = re.search(
        r"hm\(cfg\.call_window_end, '(\d\d):(\d\d)'\)\.minus\(\{ minutes: (\d+) \}\)", text
    )
    if not start or not end:
        raise AssertionError("Anrufzeiten im Gate nicht gefunden")
    return (
        int(start.group(1)) * 60 + int(start.group(2)),
        int(end.group(1)) * 60 + int(end.group(2)) - int(end.group(3)),
    )


def window_minutes() -> int:
    start, last = call_window()
    return last - start


# ---------------------------------------------------------------------------------------------
# 3. Wege je Workflow (von Hand aus den Verbindungen gelesen)
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Step:
    """Ein Airtable-Node auf einem Weg.

    ``items``: Einträge, die der Node verarbeitet (Schreiben, ``get``). ``pages``: Seiten je
    100 Treffer (Lesen mit ``returnAll``). Ein Text ist eine Variable, z. B. ``"k"``; fehlt ihr
    Wert, gilt 1.
    """

    node: str
    items: int | str = 1
    pages: int | str = 1


@dataclass(frozen=True)
class Sub:
    """Aufruf eines anderen Workflows auf einem seiner Wege."""

    file: str
    path: str
    times: int | str = 1


@dataclass(frozen=True)
class Http:
    """Direkter HTTP-Aufruf gegen Airtable (ein Aufruf je Eintrag)."""

    node: str
    items: int | str = 1


@dataclass(frozen=True)
class Route:
    title: str
    steps: tuple[Step | Sub | Http, ...]


def _p(title: str, *steps: Step | Sub | Http | str) -> Route:
    return Route(title, tuple(Step(s) if isinstance(s, str) else s for s in steps))


# „Write heartbeat“ (#536): Lebenszeichen, bei jedem Lauf einmal, vor dem Gate (gerechnet mit
# angelegtem Schlüssel ``dispatcher_last_run``; ohne ihn entfällt die Anfrage).
_DISP_GATE = ("Load config", "Write heartbeat", "Find offerable channels")
_DISP_LEADS = (
    *_DISP_GATE,
    Step("Find active calls", pages="pa"),
    "Find campaigns",
    "Find eligible leads",
)
_DISP_FULL = (
    *_DISP_LEADS,
    "Find priority leads",
    "Find due appointments",
    "Find guides",
    "Find actions",
    Step("Find calls today", pages="pc"),
    "Find blocked leads",
    "Find blocked companies",
)
_DISP_DIAL = (
    *_DISP_FULL,
    Step("Re-read lead", items="k"),
    Step("Reserve lead", items="k"),
    "Re-check kill switch",
    "Read reservations",
    "Find first calls",
    "Find postings",
    Step("Create call record", items="k"),
)
_TOOLS = ("Load config", "Get lead", "Find call")
_INBOUND = ("Load config", "Find call", "Find campaigns", "Find guides", "Find actions")
# „Find offer“ und „Find action“ (#231) stehen in der Kette vor „Render mail“ und laufen bei jeder
# Mail genau einmal (``executeOnce``, ``limit: 1``), auch ohne ``angebot_id`` und ohne Aktion: Dann
# suchen sie nach ``RECORD_ID()='none'`` und finden nichts, die Anfrage geht trotzdem raus.
_MAIL = (
    "Load config",
    "Find template",
    "Find existing follow-up",
    "Get lead",
    "Find offer",
    "Find action",
)
_INVOICE = (
    "Invoice: load config",
    "Invoice: find offer",
    "Invoice: find payment",
    "Invoice: find follow-up",
    "Invoice: get lead",
)
_INVOICE_DONE = (
    *_INVOICE,
    "Invoice: recheck payment",
    "Invoice: store payment",
    "Invoice: update offer",
    "Invoice: update lead",
    "Invoice: store follow-up",
)
_NACH = (
    "Load config",
    "Find paid payments",
    "Find submissions",
    "Find paid leads",
    "Find payment mails",
    "Find questions",
)
_ABGLEICH = (
    "Load config",
    "Find calls without result",
    "Find missed appointments",
    "Load callback config",
    "Find overdue callbacks",
)
_ALERT = ("Load config", "Find recent log", "Find failed mails", "Find calls without result")
# „Find campaigns“ und „Find actions“ (#231) laufen nach „List packages“ je Lauf einmal
# (``executeOnce``, ``returnAll``), sobald es ein versendetes Angebot gibt; ohne Angebot endet der
# Lauf nach „Find sent offers“. Gerechnet ist je eine Seite (bis 100 Kampagnen bzw. Aktionen).
_FU = (
    "Load config",
    "Find sent offers",
    "Find follow-ups",
    "Find open leads",
    "List packages",
    "Find campaigns",
    "Find actions",
)
# Kampagnen-Import (#245): Die vier Lese-Nodes laufen bei jedem gültigen Aufruf, auch bei „nur
# prüfen“. Eine ungültige Anfrage oder Datei endet vor dem ersten Airtable-Node (0 Anfragen).
_KI_READ = ("Kampagne suchen", "Leitfäden lesen", "Lead-Regeln lesen", "Aktionen lesen")
_VORSCHLAG = ("Find open proposals", "Load config", "Find applied proposals", "Find rules")

# #223: Der Tagesbericht liest je Lauf zusätzlich die Angebote der Zahlungen im Zeitraum („Find paid
# offers“, eine Anfrage, auch ohne Zahlung: dann sucht sie nach ``RECORD_ID()='none'``), alle
# Kampagnen, die Leitfäden (Aktiv, Test) und die aktiven Aktionen (gerechnet ist je eine Seite,
# also bis 100 Datensätze je Tabelle, wie bei der Follow-up-Sequenz) und die Leads, die der
# Dispatcher grundsätzlich wählen dürfte (nur hier je 100 eine Anfrage, ``pl``). Alle fünf laufen
# bei jedem Lauf einmal (``executeOnce``, ``alwaysOutputData``, Fehler halten den Lauf nicht auf).
# „Write campaign notices“ läuft nur, wenn ein Hinweis neu ist: je neuem Eintrag eine Anfrage
# (``m``).
_REPORT = (
    "Load config",
    Step("Find calls", pages="pc"),
    # #611: offene Fragen, eigene Abfrage über denselben Zeitraum.
    Step("Find open questions", pages="pc"),
    "Find offers",
    "Find payments",
    "Find paid offers",
    "Find errors",
    "Find campaigns",
    "Find guides",
    "Find actions",
    Step("Find dialable leads", pages="pl"),
    # #219: anbietbarer Kanal (dritter Grund für den Testbetrieb, statt Platzhalter-Paket),
    # ``limit: 1``.
    "Find offerable channels",
    # #224: Testanrufe mit Kampagne und Leitfaden-Version („Aktiv ohne Testlauf“), ohne Zeitraum:
    # je 100 Testanrufe eine Anfrage (``pt``); läuft bei jedem Lauf einmal (``executeOnce``).
    Step("Find test calls", pages="pt"),
    # #233: Kosten und Monatsbudget. Alle Anrufe des Monats bis zum Ende des Zeitraums (je 100 eine
    # Anfrage, ``pm``), Quell-Läufe und bezahlte Zahlungen des Monats (je eine Seite gerechnet).
    # Alle drei laufen bei jedem Lauf einmal (``executeOnce``, ``alwaysOutputData``).
    Step("Find month calls", pages="pm"),
    "Find month runs",
    "Find month payments",
)

# Je Datei: Wege mit Namen. ``USUAL`` und ``LONGEST`` unten nennen den üblichen und den längsten.
PATHS: dict[str, dict[str, Route]] = {
    "dispatcher.ts": {
        "gate_closed": _p("Kill-Switch aus, außerhalb der Anrufzeit oder Sperrtag", *_DISP_GATE),
        "no_lead": _p("Anrufzeit, kein wählbarer Lead", *_DISP_LEADS),
        "lines_full": _p("Anrufzeit, alle Leitungen belegt", *_DISP_FULL),
        "dial": _p("wählt k Leads", *_DISP_DIAL),
        "dial_failed": _p(
            "wählt, LiveKit lehnt ab (danach Fehler-Stopp)",
            *_DISP_DIAL,
            Step("Dispatch failed: mark lead", items="k"),
        ),
    },
    "agent-tools.ts": {
        "report_error": _p("report_error, technische Fehler (#697)", "Error report: store"),
        "get_packages": _p("get_packages", *_TOOLS, "List active packages"),
        "qualify_lead": _p("qualify_lead", *_TOOLS, "Qualify: update lead"),
        "kanaele_empfehlen": _p(
            "kanaele_empfehlen",
            *_TOOLS,
            "Channels: find actions",
            "List active channels",
            "Channels: find statements",
        ),
        # „Channels: find rules“ läuft nur mit Config.empfehlungsregeln_tabelle (ADR-0038, C).
        "kanaele_empfehlen_rules": _p(
            "kanaele_empfehlen mit Tabelle Empfehlungsregeln",
            *_TOOLS,
            "Channels: find actions",
            "List active channels",
            "Channels: find statements",
            "Channels: find rules",
        ),
        # Ganzer Katalog: 198 Einträge, also zwei Seiten (Stand 2026-12-21).
        "kanal_suchen": _p(
            "kanal_suchen (ganzer Katalog, 198 Einträge)",
            *_TOOLS,
            Step("Search: list catalog", pages=2),
            "Channels: find statements",
        ),
        "create_offer": _p(
            "create_offer, neues Angebot",
            *_TOOLS,
            "Offer: find existing",
            "Offer: find package",
            "Offer: find channels",
            "Offer: find actions",
            "Offer: create record",
            "Offer: update lead",
        ),
        "send_followup": _p(
            "send_followup, Mail geht raus",
            *_TOOLS,
            "Follow-up: find offer",
            "Follow-up: list packages",
            "Follow-up: list channels",
            Sub("mail-senden.ts", "sent"),
            "Follow-up: mark offer sent",
        ),
        "schedule_second_call": _p(
            "schedule_second_call mit Bestätigungsmail",
            *_TOOLS,
            "Appointment: find existing",
            "Appointment: create record",
            "Appointment: update lead",
            Sub("mail-senden.ts", "sent"),
        ),
        "send_payment_link": _p(
            "send_payment_link, Rechnung entsteht", *_TOOLS, Sub("zahlung.ts", "invoice")
        ),
        "send_payment_link_failed": _p(
            "send_payment_link, Versand durch Stripe scheitert",
            *_TOOLS,
            Sub("zahlung.ts", "invoice_send_failed"),
        ),
        "save_billing_address": _p("save_billing_address", *_TOOLS, "Billing address: update lead"),
        "log_call_outcome": _p(
            "log_call_outcome (der Sofort-Lauf des Dispatchers danach zählt eigens)",
            *_TOOLS,
            "Outcome: store call",
            "Outcome: update lead",
        ),
        "log_call_outcome_inbound": _p(
            "log_call_outcome, eingehender Anruf eines Leads mit Kampagne (#639)",
            *_TOOLS,
            "Outcome: find campaign",
            "Outcome: store call",
            "Outcome: update lead",
        ),
        "log_call_outcome_human": _p(
            "log_call_outcome, Person möchte einen Menschen sprechen (#637)",
            *_TOOLS,
            "Outcome: store call",
            "Outcome: update lead",
            "Outcome: log human request",
        ),
        "log_call_outcome_questions": _p(
            "log_call_outcome mit offenen Fragen (#611)",
            *_TOOLS,
            "Outcome: store call",
            "Outcome: update lead",
            "Outcome: store open questions",
        ),
    },
    "mail-senden.ts": {
        "sent": _p("Mail gesendet", *_MAIL, "Claim follow-up", "Store sent follow-up"),
        "failed": _p("Gmail-Fehler", *_MAIL, "Claim follow-up", "Store failed follow-up"),
        "blocked": _p("Versand blockiert", *_MAIL, "Store blocked follow-up"),
    },
    "inbound.ts": {
        "lookup_known": _p(
            "lookup_caller, Anrufer bekannt",
            *_INBOUND,
            "Lookup: find caller",
            "Lookup: find leads",
            "Lookup: find postings",
            "Lookup: store call",
            "Lookup: block dispatcher",
        ),
        "link": _p(
            "link_inbound_call",
            *_INBOUND,
            "Link: get lead",
            "Link: find posting",
            "Link: store call",
            "Link: block dispatcher",
        ),
        "create": _p(
            "create_inbound_lead, neuer Lead",
            *_INBOUND,
            "Create: find by phone",
            "Create: lead record",
            "Create: store call",
        ),
    },
    "alert.ts": {
        "quiet": _p("nichts zu melden", *_ALERT),
        "alert": _p(
            "ein neuer Eintrag, eine Meldung",
            *_ALERT,
            Step("Write new log entries", items="d"),
            Step("Mark alerts sent", items="a"),
        ),
    },
    "ergebnisabgleich.ts": {
        "quiet": _p("nichts zu tun", *_ABGLEICH),
        "all": _p(
            "je ein hängender Anruf, verpasster Zweittermin, überfälliger Rückruf",
            *_ABGLEICH,
            Step("Mark calls failed", items="k"),
            Step("Lock leads for review", items="k"),
            "Find second calls",
            Step("Mark appointments rescheduled", items="m"),
            Step("Lock leads with missed appointment", items="m"),
            Step("Log overdue callbacks", items="c"),
        ),
    },
    "nach-zahlung.ts": {
        "quiet": _p("Zeitplan, nichts zu tun", *_NACH),
        "new_customer": _p(
            "Zeitplan, eine neue Zahlung",
            *_NACH,
            Step("Create submissions", items="n"),
            Sub("mail-senden.ts", "sent", times="n"),
            Step("Update submissions", items="n"),
            Step("Update leads", items="n"),
            Step("Write warnings", items="n"),
        ),
        "form": _p(
            "Formular ausgefüllt, eine Datei",
            "Form: load config",
            "Form: find submission",
            "Form: find questions",
            "Save answers",
            Http("Upload file", items="f"),
        ),
        "form_task_failed": _p(
            "Formular ausgefüllt, Telegram-Aufgabe scheitert (#523)",
            "Form: load config",
            "Form: find submission",
            "Form: find questions",
            "Save answers",
            Http("Upload file", items="f"),
            "Form: write warning",
        ),
    },
    "zahlung.ts": {
        "invoice": _p("Rechnung anlegen", *_INVOICE_DONE),
        "invoice_send_failed": _p(
            "Rechnung anlegen, Versand durch Stripe scheitert",
            *_INVOICE_DONE,
            "Invoice: write send log",
        ),
        "invoice_blocked": _p("Rechnung gesperrt", *_INVOICE, "Invoice: write block log"),
        "webhook_paid": _p(
            "Stripe meldet bezahlt",
            "Webhook: find payment",
            "Webhook: update offer",
            "Webhook: update lead",
            "Webhook: update payment",
        ),
        "webhook_mismatch": _p(
            "Stripe meldet anderen Betrag",
            "Webhook: find payment",
            "Webhook: write log",
            "Webhook: mark mismatch",
        ),
        "daily": _p("täglicher Abgleich, nichts auffällig", "Daily: pending payments"),
        "daily_log": _p(
            "täglicher Abgleich, ein Eintrag",
            "Daily: pending payments",
            Step("Daily: write log", items="n"),
        ),
    },
    "follow-up-sequenz.ts": {
        "no_offers": _p("kein versendetes Angebot", "Load config", "Find sent offers"),
        "nothing_due": _p("Angebote da, kein Follow-up fällig", *_FU),
        "one_due": _p("ein Follow-up fällig", *_FU, Sub("mail-senden.ts", "sent", times="n")),
    },
    "tagesbericht.ts": {
        "report": _p("Bericht, kein neuer Hinweis je Kampagne", *_REPORT),
        "report_notice": _p(
            "Bericht, ein neuer Hinweis je Kampagne",
            *_REPORT,
            Step("Write campaign notices", items="m"),
        ),
    },
    "vorschlag-umsetzen.ts": {
        "idle": _p("kein offener Vorschlag", "Find open proposals"),
        "waiting": _p("Vorschläge warten auf die Entscheidung", *_VORSCHLAG),
        "apply": _p(
            "ein Vorschlag angenommen, eine Regel geändert",
            *_VORSCHLAG,
            "Re-read rules",
            Step("Mark proposals before write", items="n"),
            Step("Update rule terms", items="n"),
            Step("Update proposals", items="n"),
            "Log run",
        ),
    },
    "loeschfrist.ts": {
        "dry_run": _p(
            "Probelauf",
            "Load config",
            Step("Find leads", pages="pl"),
            Step("Find ads", pages="pa"),
            "Find calls",
            "Find follow-ups",
            "Log run",
        ),
        "delete": _p(
            "ein Lead mit Anzeige, Anruf und Follow-up fällig",
            "Load config",
            Step("Find leads", pages="pl"),
            Step("Find ads", pages="pa"),
            "Find calls",
            "Find follow-ups",
            "Log run",
            Step("Clear ad data", items="n"),
            Step("Clear personal data", items="n"),
            Step("Clear call data", items="n"),
            Step("Clear follow-up recipient", items="n"),
        ),
    },
    "fehler-stopp.ts": {"stop": _p("Wählen abschalten", "Load config", "Turn off dialing")},
    "livekit-ereignisse.ts": {
        "result_known": _p("room_finished, Ergebnis liegt vor", "Find reserved lead", "Find call"),
        "release": _p(
            "room_finished ohne Ergebnis (der Sofort-Lauf des Dispatchers danach zählt eigens)",
            "Find reserved lead",
            "Find call",
            "Re-check call",
            "Re-check lead",
            "Mark call failed",
            "Re-check lead after call",
            "Release lead",
        ),
        "late_outcome": _p(
            "Ergebnis kam beim Markieren an (#282): Lead bleibt frei, Eintrag im Fehler-Log",
            "Find reserved lead",
            "Find call",
            "Re-check call",
            "Re-check lead",
            "Mark call failed",
            "Re-check lead after call",
            "Write late outcome log",
        ),
        "dnc_ok": _p(
            "Merkmal dnc_pending, Sperre steht schon (#532)", "DNC: find call", "DNC: find leads"
        ),
        "dnc_repair": _p(
            "Merkmal dnc_pending, Sperre fehlt: nachtragen und Fehler-Log (#532)",
            "DNC: find call",
            "DNC: find leads",
            "DNC: lock lead",
            "DNC: store call result",
            "DNC: write log",
        ),
    },
    "lead-quellen.ts": {
        "import": _p(
            "Import aus Apify",
            Step("Firmen lesen", pages="pf"),
            Step("Quell-Läufe speichern", items="runs"),
            Step("Firma aktualisieren", items="known"),
            Step("Firma anlegen", items="new"),
            Step("Firmen neu lesen", pages="pf_again"),
            Step("Stellenanzeigen speichern", items="ads_written"),
        ),
    },
    "lead-quellen-theirstack.ts": {
        "import": _p(
            "Import aus TheirStack",
            "Config lesen",
            "Sperre setzen",
            "Sperren lesen",
            "Kampagnen lesen",
            "Lead-Regeln lesen",
            Step("Stellenanzeigen lesen", pages="pa"),
            Step("Quell-Läufe des Monats lesen", pages="pm"),
            Step("Quell-Läufe vormerken", items="runs"),
            Step("Firmen lesen", pages="pf"),
            Step("Quell-Läufe speichern", items="runs"),
            Step("Firma aktualisieren", items="known"),
            Step("Firma anlegen", items="new"),
            Step("Firmen neu lesen", pages="pf_again"),
            Step("Stellenanzeigen speichern", items="ads_written"),
            Http("Datensatz hochladen", items="ads"),
            "Lauf protokollieren",
            "Sperre lösen",
        ),
        "count_only": _p(
            "Nur zählen (Webhook oder Zeitplan ohne scraping_schreiben)",
            "Config lesen",
            "Sperre setzen",
            "Sperren lesen",
            "Kampagnen lesen",
            "Lead-Regeln lesen",
            Step("Stellenanzeigen lesen", pages="pa"),
            Step("Quell-Läufe des Monats lesen", pages="pm"),
            "Sperre lösen",
        ),
        # #217: der Zeitplan läuft stündlich; fällig ist nur die Stunde aus Config.
        "tick_idle": _p("Zeitplan, nicht fällig oder Scraping aus", "Config lesen"),
        "start_refused": _p(
            "Webhook abgelehnt (Scraping aus)", "Config lesen", "Abbruch protokollieren"
        ),
        "locked": _p(
            "Abbruch, weil ein anderer Lauf die Sperre hat",
            "Config lesen",
            "Sperre setzen",
            "Sperren lesen",
            "Sperre-Abbruch protokollieren",
            "Sperre lösen",
        ),
        "plan_stopped": _p(
            "Automatischer Start, jede Regel durch Deckel oder fehlenden Wert gestoppt",
            "Config lesen",
            "Sperre setzen",
            "Sperren lesen",
            "Kampagnen lesen",
            "Lead-Regeln lesen",
            Step("Stellenanzeigen lesen", pages="pa"),
            Step("Quell-Läufe des Monats lesen", pages="pm"),
            "Planung melden",
            "Sperre lösen",
        ),
    },
    # #258, nur Quelltext. Der Eingang schreibt nur bei falscher Signatur (höchstens eine Zeile je
    # Stunde); eine gültige Zustellung geht nur in den Puffer (n8n-Data-Table, kein Airtable).
    "theirstack-eingang.ts": {
        "bad_signature": _p(
            "Falsche Signatur (höchstens einmal je Stunde protokolliert)",
            "Signatur-Fehler protokollieren",
        ),
    },
    # #483, nur Quelltext. Einmal je Gespräch: eine Suche nach der Call-ID. Dieses Modell zählt
    # nur Airtable-Aufrufe; das Schreiben der Datei geht nach R2 (S3-Node) und kostet keinen.
    "transkript-ablegen.ts": {
        "store": _p("Transkript eines Gesprächs ablegen", "Find call"),
    },
    # Stündlich; ohne offenes Ereignis im Puffer endet der Lauf vor dem ersten Airtable-Node.
    "theirstack-import.ts": {
        "import": _p(
            "Sammel-Import aus dem Webhook-Puffer (höchstens 100 Ereignisse)",
            Step("Stellenanzeigen lesen", pages="pa"),
            Step("Firmen lesen", pages="pf"),
            "Schalter lesen",  # #306: theirstack_original_url
            Step("Quell-Läufe speichern", items="runs"),
            Step("Firma aktualisieren", items="known"),
            Step("Firma anlegen", items="new"),
            Step("Firmen neu lesen", pages="pf_again"),
            Step("Stellenanzeigen speichern", items="ads"),
            Http("Datensatz hochladen", items="ads"),
            Step("Online aus", items="closed"),
            "Import protokollieren",
        ),
        "monitor": _p(
            "Tägliche Überwachung (Guthaben, Tage ohne Ereignis)",
            "Config lesen",
            Step("Meldungen schreiben", items="m"),
        ),
    },
    "leads-aus-firmen.ts": {
        "build": _p(
            "Leads berechnen",
            Step("Firmen lesen", pages="pf"),
            Step("Stellenanzeigen lesen", pages="pa"),
            Step("Leads lesen", pages="pl"),
            "Kampagnen lesen",
            "Lead-Regeln lesen",
            "Config lesen",  # #501, #629: Wiederansprache
            Step("Lead aktualisieren", items="known"),
            Step("Lead anlegen", items="new"),
        ),
    },
    "anzeigentext-nachtragen.ts": {
        "backfill": _p(
            "Nachtrag (einmalig, erledigt)",
            Step("Stellenanzeigen lesen", pages="pa"),
            Step("Firmen lesen", pages="pf"),
            Step("Anzeige aktualisieren", items="ads"),
            Step("Firma aktualisieren", items="known"),
        ),
    },
    "import-stichprobe.ts": {
        "import": _p(
            "Stichprobe importieren",
            Step("Alle Leads lesen", pages="pl"),
            Step("Neue Leads anlegen", items="new"),
        ),
    },
    "lead-stichprobe.ts": {},
    "kampagnen-import.ts": {
        "check": _p(
            "nur prüfen, oder die Kampagne gibt es schon und es wurde nichts gewählt", *_KI_READ
        ),
        "create": _p(
            "neue Kampagne anlegen",
            *_KI_READ,
            "Kampagne anlegen",
            Http("Aufnahme-Datei anhängen"),
            Step("Leitfäden anlegen", items="lf"),
            "Lead-Regel anlegen",
            Step("Aktionen anlegen", items="ak"),
            "Kampagne abschließen",
            "Import protokollieren",
        ),
        "add": _p(
            "vorhandenen Entwurf ergänzen",
            *_KI_READ,
            "Kampagne ergänzen",
            Http("Aufnahme-Datei anhängen"),
            Step("Leitfäden anlegen", items="lf"),
            "Lead-Regel anlegen",
            Step("Aktionen anlegen", items="ak"),
            "Kampagne abschließen",
            "Import protokollieren",
        ),
    },
}

# Üblicher und längster Weg je Datei (Namen aus PATHS). Variablen ohne Wert stehen auf 1.
USUAL: dict[str, str] = {
    "dispatcher.ts": "lines_full",
    "agent-tools.ts": "log_call_outcome",
    "mail-senden.ts": "sent",
    "inbound.ts": "lookup_known",
    "alert.ts": "quiet",
    "ergebnisabgleich.ts": "quiet",
    "nach-zahlung.ts": "quiet",
    "zahlung.ts": "daily",
    "follow-up-sequenz.ts": "nothing_due",
    "tagesbericht.ts": "report",
    "loeschfrist.ts": "dry_run",
    "vorschlag-umsetzen.ts": "idle",
    "fehler-stopp.ts": "stop",
    "livekit-ereignisse.ts": "result_known",
    "lead-quellen.ts": "import",
    # Seit #217 ist der stündliche Takt ohne fälligen Lauf der häufigste Weg.
    "lead-quellen-theirstack.ts": "tick_idle",
    "leads-aus-firmen.ts": "build",
    "theirstack-eingang.ts": "bad_signature",
    "transkript-ablegen.ts": "store",
    "theirstack-import.ts": "import",
    "anzeigentext-nachtragen.ts": "backfill",
    "import-stichprobe.ts": "import",
    "kampagnen-import.ts": "check",
}
LONGEST: dict[str, str] = {
    **USUAL,
    "dispatcher.ts": "dial_failed",
    "agent-tools.ts": "send_payment_link_failed",
    "alert.ts": "alert",
    "ergebnisabgleich.ts": "all",
    "nach-zahlung.ts": "new_customer",
    "zahlung.ts": "invoice_send_failed",
    "follow-up-sequenz.ts": "one_due",
    "tagesbericht.ts": "report_notice",
    "loeschfrist.ts": "delete",
    "vorschlag-umsetzen.ts": "apply",
    "livekit-ereignisse.ts": "release",
    "lead-quellen-theirstack.ts": "import",
    "kampagnen-import.ts": "create",
}
# Beispielmengen für die manuellen Importe. Stand der Tabellen laut n8n/workflows/README.md
# (2026-12-07): 202 Firmen, 216 Stellenanzeigen, 59 Leads, davon 55 echte. Höchstens 268 Anzeigen
# je TheirStack-Lauf (THEIRSTACK_MAX_CREDITS_PER_RUN). ``pf_again`` und ``ads_written`` verdoppeln
# sich, wenn ein Lauf bekannte und neue Firmen hat (README, „Lead-Quellen“, Grenzen).
EXAMPLE_VARS: dict[str, dict[str, int]] = {
    # 100 Anzeigen von 94 Firmen (Verhältnis wie im Bestand), bekannte und neue Firmen im Lauf.
    "lead-quellen.ts": {
        "pf": 3,
        "runs": 2,
        "known": 14,
        "new": 80,
        "pf_again": 6,
        "ads_written": 200,
    },
    # Voller Lauf: 268 Anzeigen, 5 Töpfe, 251 Firmen, bekannte und neue Firmen im Lauf.
    "lead-quellen-theirstack.ts": {
        "pa": 3,
        "pm": 1,
        "pf": 3,
        "runs": 5,
        "known": 51,
        "new": 200,
        "pf_again": 10,
        "ads_written": 536,
        "ads": 268,
    },
    # Voller Sammel-Import (#258): 100 job.new von 90 Firmen, davon 10 bekannt, 3 Fundorte,
    # 10 job.closed für gespeicherte Anzeigen. Keine Doppelung von pf_again und ads: jede Stufe
    # läuft genau einmal (README, „TheirStack-Import“).
    "theirstack-import.ts": {
        "pa": 3,
        "pf": 3,
        "runs": 3,
        "known": 10,
        "new": 80,
        "pf_again": 3,
        "ads": 100,
        "closed": 10,
    },
    # Lauf vom 2026-12-07: 55 Leads aktualisiert, keiner neu.
    "leads-aus-firmen.ts": {"pf": 3, "pa": 3, "pl": 1, "known": 55, "new": 0},
    # Schreiblauf vom 2026-12-07 als Obergrenze: jede Anzeige und jede Firma einmal.
    "anzeigentext-nachtragen.ts": {"pa": 3, "pf": 3, "ads": 216, "known": 202},
    # Obergrenze des Workflows: 200 Leads je Lauf.
    "import-stichprobe.ts": {"pl": 1, "new": 200},
    # Obergrenze der Aufnahme-Datei (kampagne.schema.json): 20 Leitfäden, 30 Aktionen.
    "kampagnen-import.ts": {"lf": 20, "ak": 30},
}


def _value(raw: int | str, values: dict[str, int]) -> int:
    return raw if isinstance(raw, int) else values.get(raw, 1)


def step_requests(node: AirtableNode, items: int, pages: int) -> int:
    """Anfragen eines Airtable-Nodes bei einer Ausführung.

    Belegt am Quelltext des n8n-Nodes (``Airtable/v2``, gelesen 2026-12-10):
    ``search`` mit ``returnAll`` ruft je 100 Treffer einmal ab (``pageSize = 100``), mindestens
    einmal; mit ``limit`` genau einmal. ``get``, ``create``, ``update``, ``upsert`` und
    ``deleteRecord`` senden je Eintrag eine Anfrage. ``update`` ohne Abgleich über ``id`` läse
    vorher die ganze Tabelle; das kommt im Repo nicht vor und ist hier ein Fehler.
    """
    if node.operation == "search":
        per_run = max(1, pages) if node.return_all else 1
        return per_run if node.execute_once else per_run * items
    if node.operation == "update" and node.match_on_id is False:
        raise AssertionError(f"{node.name}: update ohne id liest vorher die ganze Tabelle")
    if node.operation in {"get", "create", "update", "upsert", "deleteRecord"}:
        return 1 if node.execute_once else items
    raise AssertionError(f"{node.name}: unbekannte Operation {node.operation}")


def requests(filename: str, path: str, **values: int) -> int:
    """Airtable-Anfragen auf einem Weg, Sub-Workflows eingerechnet."""
    wf = workflow(filename)
    total = 0
    for step in PATHS[filename][path].steps:
        if isinstance(step, Sub):
            total += _value(step.times, values) * requests(step.file, step.path)
        elif isinstance(step, Http):
            if step.node not in {h.name for h in wf.http_airtable}:
                raise KeyError(f"{filename}: HTTP-Node {step.node!r} fehlt")
            total += _value(step.items, values)
        else:
            total += step_requests(
                wf.node(step.node), _value(step.items, values), _value(step.pages, values)
            )
    return total


def usual(filename: str) -> int:
    return requests(filename, USUAL[filename], **EXAMPLE_VARS.get(filename, {}))


def longest(filename: str) -> int:
    return requests(filename, LONGEST[filename], **EXAMPLE_VARS.get(filename, {}))


def pages(records: float) -> int:
    """Anfragen, um ``records`` Treffer zu lesen: je 100 eine, mindestens eine."""
    return max(1, math.ceil(records / PAGE_SIZE))


# ---------------------------------------------------------------------------------------------
# 4. Hochrechnung
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Assumptions:
    """Alle Annahmen der Hochrechnung an einer Stelle. Nichts davon ist gemessen."""

    workdays: int = 22  # Montag bis Freitag in einem Monat (21 bis 23)
    # Wochenendtage eines Monats mit 30 Tagen: 8, hier je zur Hälfte Samstag und Sonntag. Ein echter
    # Monat hat 4 oder 5 von jedem. Das wirkt nur auf Zeitpläne, die Samstag und Sonntag
    # verschieden behandeln; im Quelltext gibt es heute keinen.
    saturdays: int = 4
    sundays: int = 4
    # Wählversuche je Leitung und Tag = Anrufzeit / Dauer eines Umlaufs (wählen, sprechen,
    # speichern, nachfüllen). Aus dem Quelltext: Wähl-Timeout 60 s, Gespräch höchstens 600 s,
    # Wartezeit im Dispatcher 8 bis 14 s. Der Mix daraus ist die Annahme.
    cycle_seconds: tuple[tuple[str, int], ...] = (("niedrig", 300), ("mittel", 150), ("hoch", 75))
    reach_share: float = 0.20  # Anteil der Versuche, bei denen ein Gespräch zustande kommt
    offer_share: float = 0.25  # Anteil der Gespräche mit Angebot und Angebotsmail
    second_call_share: float = 0.10  # Anteil der Gespräche mit Zweittermin und Bestätigungsmail
    followups_per_offer: int = 3  # FU1 bis FU3 (Config.fu_abstand_tage hat drei Werte)
    inbound_share: float = 0.02  # eingehende Rückrufe je Wählversuch
    # Leads mit „Letzter Versuch“ in den letzten 20 Stunden, als Anteil der Versuche eines Tages.
    active_leads_factor: float = 0.5
    # Anrufe der letzten zwei Tage (rollend) als Vielfaches der Versuche eines Tages:
    # Mo 0,5 · Di 1,5 · Mi bis Fr 2,0 im Tagesmittel.
    calls_two_days_factor: float = 1.6
    attempts_per_lead: float = 6.0  # Versuche je Lead im Schnitt (Config.max_attempts = 12)
    ads_per_lead: float = 216 / 55  # Bestand 2026-12-07: 216 Anzeigen, 55 echte Leads
    requests_per_ad: float = 3.0  # Anzeige speichern, Firma schreiben, Datensatz hochladen
    leads_today: int = 59  # n8n/workflows/README.md, 2026-12-07
    dashboard_hours: float = 1.0  # Stunden je Arbeitstag mit sichtbarer Übersicht
    dashboard_loads_per_hour: int = 60  # app.js REFRESH_MS = 60 s, Zwischenspeicher 60 s
    # „Vorschlag umsetzen“: Änderungen an Suchbegriffen je Monat, jede in einem eigenen Lauf.
    # 8 ist der Standard von Config.suchbegriffe_max_aenderungen_monat (ADR-0031).
    proposal_changes_per_month: int = 8

    @property
    def days(self) -> int:
        return self.workdays + self.saturdays + self.sundays


@dataclass(frozen=True)
class Projection:
    lines: int
    level: str
    attempts_per_day: int
    consumers: dict[str, int]
    requests_per_second: float
    call_records_per_month: int

    @property
    def total(self) -> int:
        return sum(self.consumers.values())

    @property
    def share(self) -> float:
        return self.total / MONTHLY_LIMIT


def attempts_per_line(cycle_seconds: int) -> int:
    return window_minutes() * 60 // cycle_seconds


def conversation_requests(a: Assumptions) -> float:
    """Tool-Aufrufe eines Gesprächs: Bedarf klären, Kanäle nennen; ein Teil mit Angebot, Termin."""
    offer = requests("agent-tools.ts", "create_offer") + requests("agent-tools.ts", "send_followup")
    return (
        requests("agent-tools.ts", "qualify_lead")
        + requests("agent-tools.ts", "kanaele_empfehlen")
        + a.offer_share * offer
        + a.second_call_share * requests("agent-tools.ts", "schedule_second_call")
    )


def parse_max_pages(text: str) -> dict[str, int]:
    """``MAX_PAGES`` aus ``dashboard/src/airtable.ts`` als ganze Werte (``leads: 200`` ist 200)."""
    block = re.search(r"MAX_PAGES = \{([^}]*)\}", text)
    if not block:
        raise AssertionError("MAX_PAGES im Dashboard nicht gefunden")
    return {key: int(value) for key, value in re.findall(r"\b(\w+): (\d+)\b", block.group(1))}


_MAX_PAGES: dict[str, int] = {}


def dashboard_max_pages() -> dict[str, int]:
    if not _MAX_PAGES:
        _MAX_PAGES.update(parse_max_pages(DASHBOARD_AIRTABLE.read_text(encoding="utf-8")))
    return _MAX_PAGES


def dashboard_requests_per_load(
    leads: float, calls_8_days: float, limits: dict[str, int] | None = None
) -> int:
    """Übersicht des Dashboards (``dashboard/src/airtable.ts``, ``loadRaw``).

    Je eine Anfrage für Config, Kanäle, Angebote, Zahlungen, Fehler-Log und Kampagnen; Leads und
    die Anrufe der letzten 8 Tage je 100 eine, höchstens ``MAX_PAGES`` Seiten je Tabelle (aus dem
    Quelltext des Dashboards gelesen, heute 20).
    """
    limits = limits if limits is not None else dashboard_max_pages()
    return 6 + min(limits["leads"], pages(leads)) + min(limits["calls"], pages(calls_8_days))


def _monthly(filename: str, a: Assumptions) -> int:
    return cron_of(filename).per_month(a.workdays, a.saturdays, a.sundays)


def _dispatcher_ticks() -> tuple[int, int]:
    """Läufe des Dispatchers im Takt je Arbeitstag: (in der Anrufzeit, davor oder danach)."""
    start, last = call_window()
    disp = cron_of("dispatcher.ts")
    inside = disp.between(start, last)
    return inside, disp.per_workday - inside


def proposal_workflow_month(a: Assumptions) -> int:
    """Monatsverbrauch von „Vorschlag umsetzen“ (#205), eine Annahme und keine Obergrenze.

    Jeder Lauf findet wartende Vorschläge (Weg ``waiting``; ohne offene Vorschläge wäre es
    ``idle`` mit einer Anfrage). Dazu ``proposal_changes_per_month`` Läufe, die je einen Vorschlag
    umsetzen (Weg ``apply``). Nicht eingerechnet: Schreibzugriffe für Hinweise in ``Notiz``,
    verfallene Vorschläge und die Zeile je Tag im Probelauf; ihre Zahl hängt an der Zahl der
    Vorschläge, und die steht erst mit dem Monatslauf fest.
    """
    waiting = requests("vorschlag-umsetzen.ts", "waiting")
    extra = requests("vorschlag-umsetzen.ts", "apply") - waiting
    return _monthly("vorschlag-umsetzen.ts", a) * waiting + a.proposal_changes_per_month * extra


def fixed_base(a: Assumptions, mode: str) -> dict[str, int]:
    """Verbrauch je Monat ohne einen einzigen Anruf.

    ``today``: nur was laut README in n8n aktiv ist. ``off``: alle Workflows aktiv, Kill-Switch
    aus. ``on``: alle aktiv, Wählen an, aber kein wählbarer Lead.
    """
    inside, outside = _dispatcher_ticks()
    closed = requests("dispatcher.ts", "gate_closed")
    in_window = requests("dispatcher.ts", "no_lead") if mode == "on" else closed

    def on(filename: str) -> int:
        return 1 if mode != "today" or filename in ACTIVE_TODAY else 0

    return {
        "Alert": on("alert.ts") * _monthly("alert.ts", a) * usual("alert.ts"),
        "Nach Zahlung": on("nach-zahlung.ts")
        * _monthly("nach-zahlung.ts", a)
        * usual("nach-zahlung.ts"),
        "Ergebnisabgleich": on("ergebnisabgleich.ts")
        * _monthly("ergebnisabgleich.ts", a)
        * usual("ergebnisabgleich.ts"),
        "Dispatcher im Takt": on("dispatcher.ts")
        * a.workdays
        * (outside * closed + inside * in_window),
        "Tagesbericht": on("tagesbericht.ts")
        * _monthly("tagesbericht.ts", a)
        * usual("tagesbericht.ts"),
        "Follow-up-Sequenz, Zahlung (täglich), Löschfrist": (
            on("follow-up-sequenz.ts")
            * _monthly("follow-up-sequenz.ts", a)
            * requests("follow-up-sequenz.ts", "no_offers")
            + on("zahlung.ts") * a.workdays * requests("zahlung.ts", "daily")
            + on("loeschfrist.ts") * _monthly("loeschfrist.ts", a) * usual("loeschfrist.ts")
        ),
        VORSCHLAG_KEY: on("vorschlag-umsetzen.ts") * proposal_workflow_month(a),
        # #217: Zeitplan stündlich, je Takt eine Abfrage von Config; der fällige Lauf ist der
        # Import (manuell gezählt, nicht hier).
        "Lead-Quellen (TheirStack), Zeitplan stündlich": on("lead-quellen-theirstack.ts")
        * _monthly("lead-quellen-theirstack.ts", a)
        * requests("lead-quellen-theirstack.ts", "tick_idle"),
        # Das Dashboard läuft unabhängig von n8n (seit 2026-12-01 auf vc.activi.io).
        "Dashboard (Übersicht 1 Stunde je Arbeitstag offen, Annahme)": round(
            a.workdays
            * a.dashboard_hours
            * a.dashboard_loads_per_hour
            * dashboard_requests_per_load(a.leads_today, 0)
        ),
    }


@dataclass(frozen=True)
class WhatIf:
    """Ein Vorschlag als Rechenvariante. Nichts davon ist gebaut."""

    nach_zahlung_cron: str | None = None
    alert_crons: tuple[str, ...] | None = None
    dispatcher_cron: str | None = None
    # Der Dispatcher hört nach „Find active calls“ auf, wenn keine Leitung frei ist.
    early_exit_when_lines_full: bool = False
    # „Find calls today“ entfällt (Zählfeld an der Kampagne statt Abfrage aller Anrufe).
    no_calls_today_query: bool = False
    dashboard_loads_per_hour: int | None = None


AS_IS = WhatIf()


def _runs(crons: tuple[str, ...], a: Assumptions) -> int:
    return sum(Schedule.of(c).per_month(a.workdays, a.saturdays, a.sundays) for c in crons)


def project_attempts(
    n: int,
    a: Assumptions | None = None,
    what_if: WhatIf = AS_IS,
    *,
    busy_share: float = 1.0,
    lines: int = 0,
    level: str = "",
) -> Projection:
    """Monatsverbrauch bei ``n`` Wählversuchen je Arbeitstag, alle Workflows aus ``main`` aktiv.

    ``busy_share``: Anteil der Läufe im Takt, die in der Anrufzeit alle Leitungen belegt finden
    (Weg ``lines_full``). Die übrigen finden eine freie Leitung und keinen wählbaren Lead (Weg
    ``no_lead``). Jeder Versuch wird von genau einem Lauf gewählt; das steckt im Sofort-Lauf.
    """
    a = a or Assumptions()
    month = n * a.workdays
    start, last = call_window()
    disp = (
        Schedule.of(what_if.dispatcher_cron)
        if what_if.dispatcher_cron
        else cron_of("dispatcher.ts")
    )
    inside = disp.between(start, last)
    outside = disp.per_workday - inside

    pa = pages(a.active_leads_factor * n)
    pc = pages(a.calls_two_days_factor * n)
    less = pc if what_if.no_calls_today_query else 0
    idle = requests("dispatcher.ts", "no_lead", pa=pa)
    full = requests("dispatcher.ts", "lines_full", pa=pa, pc=pc) - less
    if what_if.early_exit_when_lines_full:
        # Load config, Find offerable channels, Find active calls.
        full = idle - 1
    tick = busy_share * full + (1 - busy_share) * idle
    refill = requests("dispatcher.ts", "dial", k=1, pa=pa, pc=pc) - less
    outcome = requests("agent-tools.ts", "log_call_outcome")
    room = requests("livekit-ereignisse.ts", "result_known")
    talk = conversation_requests(a)
    # Rückruf: Zuordnung, Ergebnis und der Sofort-Lauf danach (hier: Leitungen belegt).
    inbound = (
        requests("inbound.ts", "lookup_known")
        + requests("agent-tools.ts", "log_call_outcome_inbound")
        + full
    )

    conversations = month * a.reach_share
    offers = conversations * a.offer_share
    new_leads = month / a.attempts_per_lead
    leads = a.leads_today + new_leads
    # 8 Kalendertage enthalten 6 Arbeitstage.
    load = dashboard_requests_per_load(leads, 6 * n)
    loads_per_hour = what_if.dashboard_loads_per_hour or a.dashboard_loads_per_hour
    alert_runs = _runs(what_if.alert_crons, a) if what_if.alert_crons else _monthly("alert.ts", a)
    nach_runs = (
        _runs((what_if.nach_zahlung_cron,), a)
        if what_if.nach_zahlung_cron
        else _monthly("nach-zahlung.ts", a)
    )

    consumers = {
        "Alert": alert_runs * usual("alert.ts"),
        "Nach Zahlung": nach_runs * usual("nach-zahlung.ts"),
        "Ergebnisabgleich": _monthly("ergebnisabgleich.ts", a) * usual("ergebnisabgleich.ts"),
        "Dispatcher im Takt": round(
            a.workdays * (outside * requests("dispatcher.ts", "gate_closed") + inside * tick)
        ),
        "Dispatcher Sofort-Lauf je Anrufende": month * refill,
        "Agent-Tools: Anrufergebnis": month * outcome,
        "LiveKit-Ereignisse": month * room,
        "Agent-Tools im Gespräch": round(conversations * talk),
        "Inbound (Rückrufe)": round(month * a.inbound_share * inbound),
        "Tagesbericht, Follow-up-Sequenz, Zahlung (täglich), Löschfrist": round(
            # Obergrenze für „Find dialable leads“: jeder Lead wählbar. Nicht eingerechnet: die
            # Schreibzugriffe für neue Hinweise je Kampagne (Weg ``report_notice``, je Hinweis
            # eine Anfrage); ihre Zahl hängt an Ereignissen und steht so im Dokument, Abschnitt 6.
            # „Find month calls“ (#233): Obergrenze alle Anrufe eines Monats.
            # „Find test calls“ (#224): gerechnet ist eine Seite, also bis 100 Testanrufe mit
            # Kampagne insgesamt (Annahme; die Zahl wächst mit jedem Testanruf und ist unbekannt).
            a.workdays
            * requests("tagesbericht.ts", "report", pc=pages(n), pl=pages(leads), pm=pages(month))
            + a.workdays * requests("follow-up-sequenz.ts", "nothing_due")
            + offers * a.followups_per_offer * requests("mail-senden.ts", "sent")
            + a.workdays * requests("zahlung.ts", "daily")
            + a.days * requests("loeschfrist.ts", "dry_run", pl=pages(leads))
        ),
        VORSCHLAG_KEY: proposal_workflow_month(a),
        "Lead-Nachschub (Import)": round(new_leads * (a.ads_per_lead * a.requests_per_ad + 1)),
        "Dashboard (Übersicht 1 Stunde je Arbeitstag offen, Annahme)": round(
            a.workdays * a.dashboard_hours * loads_per_hour * load
        ),
    }
    in_window = (
        inside * tick
        + n * (refill + outcome + room)
        + n * a.reach_share * talk
        + n * a.inbound_share * inbound
    )
    return Projection(
        lines=lines,
        level=level,
        attempts_per_day=n,
        consumers=consumers,
        requests_per_second=in_window / (window_minutes() * 60),
        call_records_per_month=month,
    )


def project(
    lines: int, level: str, a: Assumptions | None = None, what_if: WhatIf = AS_IS
) -> Projection:
    """Monatsverbrauch für ``lines`` Leitungen bei einem Tempo aus ``Assumptions.cycle_seconds``."""
    a = a or Assumptions()
    n = lines * attempts_per_line(dict(a.cycle_seconds)[level])
    return project_attempts(n, a, what_if, busy_share=1.0, lines=lines, level=level)


def max_attempts_per_day(
    budget: int, a: Assumptions | None = None, what_if: WhatIf = AS_IS, *, busy_share: float = 1.0
) -> int:
    """Meiste Wählversuche je Arbeitstag, mit der der Monat im Budget bleibt (-1: keine)."""
    a = a or Assumptions()

    def fits(n: int) -> bool:
        return project_attempts(n, a, what_if, busy_share=busy_share).total <= budget

    if not fits(0):
        return -1
    lo, hi = 0, 1
    while fits(hi):
        lo, hi = hi, hi * 2
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if fits(mid) else (lo, mid)
    return lo


# Vorschläge als Rechenvarianten (Abschnitt „Vorschläge“ im Dokument). Reihenfolge = Tabelle F.
PROPOSALS: dict[str, tuple[str, WhatIf]] = {
    "V1": (
        "„Nach Zahlung“ stündlich Mo–Fr 8–18 Uhr statt alle 10 Minuten rund um die Uhr",
        WhatIf(nach_zahlung_cron="0 8-18 * * 1-5"),
    ),
    "V2": (
        "„Alert“ alle 10 Minuten nur Mo–Fr 8–19 Uhr, sonst stündlich",
        WhatIf(alert_crons=("*/10 8-19 * * 1-5", "0 0-7,20-23 * * 1-5", "0 * * * 0,6")),
    ),
    "V3": (
        "Dispatcher hört nach „Find active calls“ auf, wenn keine Leitung frei ist",
        WhatIf(early_exit_when_lines_full=True),
    ),
    "V4": (
        "„Find calls today“ durch ein Zählfeld an der Kampagne ersetzen",
        WhatIf(no_calls_today_query=True),
    ),
    "V5": (
        "Dispatcher-Takt alle 5 Minuten, nur 9–16 Uhr",
        WhatIf(dispatcher_cron="*/5 9-16 * * 1-5"),
    ),
    "V6": (
        "Dashboard: Zwischenspeicher 300 statt 60 Sekunden",
        WhatIf(dashboard_loads_per_hour=12),
    ),
}
# Zusammen gerechnet: alle außer V5 (der Takt bleibt in dieser Summe bei 2 Minuten).
COMBINED = WhatIf(
    nach_zahlung_cron="0 8-18 * * 1-5",
    alert_crons=("*/10 8-19 * * 1-5", "0 0-7,20-23 * * 1-5", "0 * * * 0,6"),
    early_exit_when_lines_full=True,
    no_calls_today_query=True,
    dashboard_loads_per_hour=12,
)


# ---------------------------------------------------------------------------------------------
# 5. Tabellen für das Dokument
# ---------------------------------------------------------------------------------------------


def _n(value: float) -> str:
    return f"{round(value):,}".replace(",", ".")


def _pct(value: float) -> str:
    return f"{value * 100:.0f} %"


def _dec(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def table_workflows() -> str:
    rows = [
        "| Workflow | Auslöser | Läufe je Arbeitstag / Wochenendtag | Airtable-Nodes"
        " (lesen / schreiben) | direkte HTTP-Aufrufe | ruft auf | üblicher Weg"
        " | längster Weg |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for f in workflow_files():
        wf = workflow(f)
        triggers = []
        # Mehrere Zeitpläne in einer Datei (TheirStack-Import, #258): je Zeitplan eine Angabe.
        scheduled = []
        for t in wf.triggers:
            triggers.append(f"{t.kind} `{t.cron}`" if t.cron else t.kind)
            if t.cron:
                s = Schedule.of(t.cron)
                weekend = (
                    str(s.per_saturday)
                    if s.per_saturday == s.per_sunday
                    else f"Sa {s.per_saturday}, So {s.per_sunday}"
                )
                scheduled.append(f"{s.per_workday} / {weekend}")
        runs = " + ".join(scheduled) if scheduled else "nach Bedarf"
        if scheduled and len(scheduled) < len(wf.triggers):
            runs += ", sonst nach Bedarf"
        if not wf.airtable:
            rows.append(f"| {wf.title} | {', '.join(triggers)} | {runs} | 0 | 0 | – | 0 | 0 |")
            continue
        reads = sum(1 for n in wf.airtable if n.operation in READ_OPS)
        subs = ", ".join(sorted({s.target for s in wf.sub_calls})) or "–"
        up, lp = PATHS[f][USUAL[f]], PATHS[f][LONGEST[f]]
        rows.append(
            f"| {wf.title} | {', '.join(triggers)} | {runs} | {len(wf.airtable)}"
            f" ({reads} / {len(wf.airtable) - reads}) | {len(wf.http_airtable)} | {subs}"
            f" | {_n(usual(f))} ({up.title}) | {_n(longest(f))} ({lp.title}) |"
        )
    return "\n".join(rows)


def table_paths() -> str:
    rows = ["| Workflow | Weg | Anfragen | Rechnung |", "| --- | --- | --- | --- |"]
    for f in workflow_files():
        wf = workflow(f)
        values = EXAMPLE_VARS.get(f, {})
        for name, path in PATHS[f].items():
            parts = []
            for step in path.steps:
                if isinstance(step, Sub):
                    count = _value(step.times, values) * requests(step.file, step.path)
                    parts.append(f"{workflow(step.file).title} ({count})")
                elif isinstance(step, Http):
                    parts.append(f"{step.node} ({_value(step.items, values)}, HTTP)")
                else:
                    count = step_requests(
                        wf.node(step.node), _value(step.items, values), _value(step.pages, values)
                    )
                    var = step.items if isinstance(step.items, str) else step.pages
                    mark = f", je {var}" if isinstance(var, str) else ""
                    parts.append(f"{step.node} ({count}{mark})")
            rows.append(
                f"| {wf.title} | {path.title} (`{name}`) | {_n(requests(f, name, **values))}"
                f" | {' + '.join(parts)} |"
            )
    return "\n".join(rows)


def table_fixed() -> str:
    a = Assumptions()
    cols = [fixed_base(a, mode) for mode in ("today", "off", "on")]
    rows = [
        "| Verbraucher | heute aktiv (Alert, Tagesbericht, Inbound) | alle aktiv, Kill-Switch aus"
        " | alle aktiv, Wählen an, kein wählbarer Lead |",
        "| --- | --- | --- | --- |",
    ]
    for key in cols[0]:
        rows.append(f"| {key} | " + " | ".join(_n(c[key]) for c in cols) + " |")
    sums = [sum(c.values()) for c in cols]
    rows.append("| **Summe je Monat** | " + " | ".join(f"**{_n(s)}**" for s in sums) + " |")
    rows.append(
        f"| Anteil an {_n(MONTHLY_LIMIT)} | "
        + " | ".join(_pct(s / MONTHLY_LIMIT) for s in sums)
        + " |"
    )
    return "\n".join(rows)


def table_projection() -> str:
    a = Assumptions()
    rows = [
        "| Leitungen | Tempo (Umlauf je Versuch) | Versuche je Arbeitstag | Aufrufe je Monat"
        " | Anteil an der Grenze | Anfragen je Sekunde in der Anrufzeit (Mittel)"
        " | neue Datensätze in `Anrufe` je Monat |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for lines in (1, 3, 5):
        for level, cycle in a.cycle_seconds:
            p = project(lines, level, a)
            rows.append(
                f"| {lines} | {level} ({cycle} s) | {_n(p.attempts_per_day)} | {_n(p.total)}"
                f" | {_pct(p.share)} | {_dec(p.requests_per_second)}"
                f" | {_n(p.call_records_per_month)} |"
            )
    return "\n".join(rows)


def table_consumers(level: str = "mittel") -> str:
    a = Assumptions()
    ps = [project(lines, level, a) for lines in (1, 3, 5)]
    rows = [
        "| Verbraucher | 1 Leitung | 3 Leitungen | 5 Leitungen |",
        "| --- | --- | --- | --- |",
    ]
    for key in sorted(ps[0].consumers, key=lambda k: -ps[0].consumers[k]):
        rows.append(f"| {key} | " + " | ".join(_n(p.consumers[key]) for p in ps) + " |")
    rows.append("| **Summe** | " + " | ".join(f"**{_n(p.total)}**" for p in ps) + " |")
    return "\n".join(rows)


def table_proposals(level: str = "mittel") -> str:
    a = Assumptions()
    base = [project(lines, level, a) for lines in (1, 3, 5)]
    rows = [
        "| Nr. | Vorschlag | Ersparnis je Monat bei 1 Leitung | bei 3 Leitungen"
        " | bei 5 Leitungen |",
        "| --- | --- | --- | --- | --- |",
    ]
    for key, (title, what_if) in PROPOSALS.items():
        saved = [b.total - project(b.lines, level, a, what_if).total for b in base]
        rows.append(f"| {key} | {title} | " + " | ".join(_n(v) for v in saved) + " |")
    after = [project(b.lines, level, a, COMBINED) for b in base]
    rows.append(
        "| | **V1 bis V4 und V6 zusammen** | "
        + " | ".join(f"**{_n(b.total - c.total)}**" for b, c in zip(base, after, strict=True))
        + " |"
    )
    rows.append(
        "| | Verbrauch danach | "
        + " | ".join(f"{_n(c.total)} ({_pct(c.share)})" for c in after)
        + " |"
    )
    return "\n".join(rows)


def table_capacity() -> str:
    a = Assumptions()
    rows = [
        "| Budget für StepSales je Monat | Wählversuche je Arbeitstag, Stand `main`"
        " | nach V1 bis V4 und V6 |",
        "| --- | --- | --- |",
    ]

    def cell(budget: int, what_if: WhatIf) -> str:
        # Spanne: Läufe im Takt finden alle Leitungen belegt (1.0) oder nie (0.0).
        found = sorted(max_attempts_per_day(budget, a, what_if, busy_share=b) for b in (1.0, 0.0))
        if found[1] < 0:
            return "keine (schon die Grundlast liegt über dem Budget)"
        if found[0] < 0:
            return f"0 bis {_n(found[1])} (untere Zahl: die Grundlast liegt über dem Budget)"
        return _n(found[0]) if found[0] == found[1] else f"{_n(found[0])} bis {_n(found[1])}"

    for share in (1.0, 0.85, 0.6):
        budget = round(MONTHLY_LIMIT * share)
        rows.append(
            f"| {_n(budget)} ({_pct(share)} der Grenze) | {cell(budget, AS_IS)}"
            f" | {cell(budget, COMBINED)} |"
        )
    return "\n".join(rows)


def generated() -> str:
    start, last = call_window()
    inside, outside = _dispatcher_ticks()
    a = Assumptions()
    return "\n\n".join(
        [
            BEGIN,
            "### Tabelle A: Workflows, Auslöser und Anfragen je Lauf (gezählt)",
            table_workflows(),
            f"Dispatcher im Takt: {inside + outside} Läufe je Arbeitstag, davon {inside} in der"
            f" Anrufzeit ({start // 60:02d}:{start % 60:02d} bis {last // 60:02d}:{last % 60:02d}"
            f" Uhr, Standard im „Gate“) und {outside} davor oder danach.",
            "### Tabelle B: alle Wege (gezählt)",
            "Je Node in Klammern die Anfragen. „je k“ heißt: eine Anfrage je Eintrag bzw. je"
            " 100 Treffer. Die Variable steht hier auf 1, bei den manuellen Importen auf der"
            " Beispielmenge aus `EXAMPLE_VARS`.",
            table_paths(),
            f"### Tabelle C: Grundlast ohne Anruf, je Monat ({a.workdays} Arbeitstage,"
            f" {a.days} Tage)",
            table_fixed(),
            "### Tabelle D: Hochrechnung, alle Workflows aus `main` aktiv",
            table_projection(),
            "### Tabelle E: Verbraucher bei mittlerem Tempo, je Monat",
            table_consumers(),
            "### Tabelle F: Vorschläge, Ersparnis bei mittlerem Tempo",
            table_proposals(),
            "### Tabelle G: Wie viele Wählversuche passen in die Grenze",
            table_capacity(),
            END,
        ]
    )


def write_doc() -> None:
    text = DOC.read_text(encoding="utf-8")
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    DOC.write_text(head + generated() + tail, encoding="utf-8")


if __name__ == "__main__":
    if "--write" in sys.argv:
        write_doc()
    else:
        print(generated())
