"""Browser-Testmodus (``STEPSALES_WEB_TEST=true``): Gespräch ohne SIP und ohne n8n.

Zweck: Stimme, Pausen, Unterbrechungen und Gesprächsführung beider Modelle per Mikrofon
prüfen, bevor Telefonie und n8n-Credentials stehen (Issue #26).

Alle Daten hier sind FIKTIV und klar als TEST gekennzeichnet. Sie sind keine echten
Paketinhalte oder Preise (die kommen in Produktion nur aus Airtable ``Pakete``).
Kein Aufruf verlässt den Prozess: kein n8n, kein Airtable, keine Mail, kein Zahlungslink.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from .n8n_client import ToolRejected
from .strategies import campaign_from_strategy

logger = logging.getLogger("stepsales.webtest")

TEST_PACKAGES: list[dict[str, Any]] = [
    {
        "package_id": "TEST_S",
        "name": "TEST-Paket S (fiktiv)",
        "leistungen": "Anzeige zusätzlich auf zwei Portalen (Testdaten)",
        "laufzeit_tage": 30,
        "listenpreis_eur_netto": 790,
        "max_rabatt_prozent": 10,
        "empfehlen_wenn": "eine Stelle, wenig Zeitdruck",
    },
    {
        "package_id": "TEST_M",
        "name": "TEST-Paket M (fiktiv)",
        "leistungen": "Anzeige zusätzlich auf fünf Portalen (Testdaten)",
        "laufzeit_tage": 30,
        "listenpreis_eur_netto": 1490,
        "max_rabatt_prozent": 10,
        "empfehlen_wenn": "mehrere Stellen oder hohe Dringlichkeit",
    },
]


# Fiktiver Kanal-Katalog (#136). Preise sind Verkaufspreise netto und FIKTIV; der echte Katalog
# liegt in Airtable `Kanäle`, Preise rechnet nur n8n. Namen echter Portale nur als Testkulisse.
TEST_CHANNELS: list[dict[str, Any]] = [
    {
        "kanal_id": "recTESTKANAL0001",
        "name": "StepStone (TEST, Preis fiktiv)",
        "art": "Jobbörse",
        "laufzeit_tage": 30,
        "preis_netto": 980,
        "pitch": "Die bekannteste Jobbörse für Fach- und Bürokräfte.",
        "empfehlen_wenn": "Büro, kaufmännisch, Vertrieb, Ingenieure, bundesweit",
    },
    {
        "kanal_id": "recTESTKANAL0002",
        "name": "TEST-Fachportal Bau (fiktiv)",
        "art": "Fachportal",
        "laufzeit_tage": 30,
        "preis_netto": 420,
        "pitch": "Hier suchen Bauleiter und Handwerker gezielt.",
        "empfehlen_wenn": "Bau, Bauleiter, Handwerk, Technik",
    },
    {
        "kanal_id": "recTESTKANAL0003",
        "name": "TEST-Regionalportal Musterstadt (fiktiv)",
        "art": "Regional",
        "laufzeit_tage": 28,
        "preis_netto": 210,
        "pitch": "Erreicht Bewerber, die in der Region bleiben wollen.",
        "empfehlen_wenn": "Musterstadt und Umgebung",
    },
    {
        "kanal_id": "recTESTKANAL0004",
        "name": "TEST-Kleinanzeigen Basis (fiktiv)",
        "art": "Basis",
        "laufzeit_tage": 30,
        "preis_netto": 70,
        "pitch": "Günstige Grundreichweite für jede Stelle.",
        "empfehlen_wenn": "kleines Budget, alle Branchen",
    },
    {
        "kanal_id": "recTESTKANAL0005",
        "name": "TEST-Social-Media-Kampagne (fiktiv)",
        "art": "Social Media",
        "laufzeit_tage": 14,
        "preis_netto": 650,
        "pitch": "Erreicht auch Leute, die gerade nicht aktiv suchen.",
        "empfehlen_wenn": "dringend, Vertrieb, Pflege, junge Zielgruppe",
    },
]
TEST_KANAL_MAX_RABATT = 10


def _words(text: Any) -> list[str]:
    import re

    return [w for w in re.split(r"[^a-zäöüß0-9]+", str(text or "").lower()) if len(w) >= 3]


# Fiktiver Anzeigentext für den Browser-Test (#152). Keine echte Anzeige, keine echte Firma.
TEST_AD_TEXT = (
    "TEST-Anzeige (fiktiv). Die TEST Musterbau GmbH sucht ab sofort einen Bauleiter (m/w/d) "
    "für den Hochbau in Musterstadt.\n\n"
    "Aufgaben: Bauvorhaben vom Start bis zur Abnahme leiten, Nachunternehmer steuern, "
    "Termine, Kosten und Qualität überwachen.\n\n"
    "Profil: abgeschlossenes Studium im Bauingenieurwesen oder Meister bzw. Techniker, "
    "mehrere Jahre Erfahrung in der Bauleitung, Führerschein Klasse B.\n\n"
    "Wir bieten: unbefristete Stelle in Vollzeit, Firmenwagen, 30 Tage Urlaub."
)
TEST_AD_URL = "https://test-portal.example.invalid/jobs/TEST-0001"


def default_metadata(room_name: str, *, hormones: bool = False) -> str:
    """Fiktiver Lead, wenn das Browser-Token keine Job-Metadaten mitbringt.

    ``hormones`` schaltet das Hormon-Modul im Web-Test ein (#360, STEPSALES_WEB_TEST_HORMONES)."""
    return json.dumps(
        {
            "lead_id": "recWEBTEST00001",
            # wird im Web-Test nie gewählt; nur für die Metadaten-Prüfung (E.164)
            "phone_number": "+4930000000000",
            "call_id": room_name,
            "call_type": "erstgespraech",
            "lead": {
                "firma": "TEST Musterbau GmbH",
                "ansprechpartner": "Herr Test",
                "rolle": "HR-Leitung",
                "anzeigen_titel": "Bauleiter (m/w/d)",
                "quelle_portal": "TEST-Portal",
                "anzeigen_text": TEST_AD_TEXT,
                "anzeigen_url": TEST_AD_URL,
            },
            # #210: ohne Kampagne kein ausgehender Anruf; hier der Entwurf von Kampagne 1
            "campaign": campaign_from_strategy(None),
            "test": True,
            **({"hormones_enabled": True} if hormones else {}),
        }
    )


class FakeToolsClient:
    """Gleiche Schnittstelle wie ToolsClient, antwortet lokal mit Testdaten.

    Bildet die fachlichen Ablehnungen nach, die n8n liefert (Rabatt über Maximum,
    fehlendes Thema beim Zweittermin), damit das Gesprächsverhalten realistisch bleibt.
    """

    def __init__(
        self, *, call_id: str, timezone: str = "Europe/Berlin", lead_id: str = "recWEBTEST00001"
    ) -> None:
        self.lead_id = lead_id
        self._call_id = call_id
        self._tz = ZoneInfo(timezone)
        self._seq = 0
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def aclose(self) -> None:
        return None

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        self._seq += 1
        clean = {k: v for k, v in (args or {}).items() if v is not None}
        self.calls.append((tool, clean))
        logger.info("web-test tool", extra={"tool": tool, "tool_args": clean})
        handler = getattr(self, f"_{tool}", None)
        if handler is None:
            raise ToolRejected("unknown_tool", f"Tool {tool} unbekannt")
        return handler(clean)

    def _get_packages(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {"packages": TEST_PACKAGES, "test_data": True}

    def _kanaele_empfehlen(self, args: dict[str, Any]) -> dict[str, Any]:
        """Vereinfachte Nachbildung von n8n „Channels result“: höchstens 3, Budget, Region."""
        budget = args.get("budget")
        if budget is not None and (not isinstance(budget, int | float) or budget <= 0):
            raise ToolRejected("invalid_budget", "budget muss eine positive Zahl sein")
        branche, region = _words(args.get("branche")), _words(args.get("region"))
        dringend = str(args.get("dringlichkeit") or "").lower() == "hoch"
        ranked = []
        for c in TEST_CHANNELS:
            regel = c["empfehlen_wenn"].lower()
            if c["art"] == "Regional" and not any(w in regel for w in region):
                continue
            score = sum(3 for w in branche if w in regel) + sum(1 for w in region if w in regel)
            score += 1 if dringend and c["art"] == "Social Media" else 0
            ranked.append((score, c))
        ranked.sort(key=lambda x: (-x[0], x[1]["preis_netto"]))
        out = [
            {k: v for k, v in c.items() if k != "empfehlen_wenn"}
            | {"warum": c["empfehlen_wenn"], "aktion": None}
            for _, c in ranked
        ]
        fits = [c for c in out if budget is None or c["preis_netto"] <= budget]
        if not fits:
            cheapest = min(out, key=lambda c: c["preis_netto"])
            return {
                "kanaele": [],
                "guenstigster": cheapest,
                "hint": (
                    "Nichts im Budget. Den günstigsten Kanal nennen und fragen, "
                    "ob das Budget passt."
                ),
                "test_data": True,
            }
        return {
            "kanaele": fits[:3],
            "hint": (
                "Erst den ersten Kanal mit einem Satz Begründung nennen, "
                "die anderen nur auf Nachfrage. Preise sind netto."
            ),
            "test_data": True,
        }

    def _qualify_lead(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {"lead_id": "recWEBTEST00001", "score": 70, "status": "qualified"}

    def _create_offer(self, args: dict[str, Any]) -> dict[str, Any]:
        discount = float(args.get("discount_percent") or 0)
        ids = args.get("kanal_ids")
        if ids:
            by_id = {c["kanal_id"]: c for c in TEST_CHANNELS}
            if len(ids) > 3 or len(set(ids)) != len(ids):
                raise ToolRejected("kanal_ids_invalid", "Ein bis drei verschiedene Kanäle")
            if any(i not in by_id for i in ids):
                raise ToolRejected("kanal_not_found", "Kanal unbekannt")
            list_price, max_d = sum(by_id[i]["preis_netto"] for i in ids), TEST_KANAL_MAX_RABATT
        else:
            pkg = next(
                (p for p in TEST_PACKAGES if p["package_id"] == args.get("package_id")), None
            )
            if pkg is None:
                raise ToolRejected("unknown_package", "Paket-ID unbekannt")
            list_price, max_d = pkg["listenpreis_eur_netto"], pkg["max_rabatt_prozent"]
        if discount > max_d:
            raise ToolRejected("discount_too_high", f"Maximal {max_d} % Rabatt möglich")
        final = round(list_price * (1 - discount / 100), 2)
        valid = (datetime.now(self._tz) + timedelta(days=7)).date().isoformat()
        return {
            "offer_id": f"{self._call_id}:create_offer:{self._seq}",
            "final_price": final,
            "currency": "EUR",
            "valid_until": valid,
            "test_data": True,
        }

    def _send_followup(self, _args: dict[str, Any]) -> dict[str, Any]:
        # gleiche Antwort wie n8n bei Erfolg; dass nichts versendet wird, steht im Modul-Docstring
        return {"status": "sent"}

    def _schedule_second_call(self, args: dict[str, Any]) -> dict[str, Any]:
        if not args.get("topic"):
            raise ToolRejected("topic_missing", "topic ist Pflicht")
        return {"termin_id": f"{self._call_id}:schedule_second_call:{self._seq}", "test_data": True}

    def _save_billing_address(self, args: dict[str, Any]) -> dict[str, Any]:
        if args.get("confirmed") is not True:
            raise ToolRejected("address_not_confirmed", "Anschrift ist nicht bestätigt")
        return {"lead_id": "recWEBTEST00001", "test_data": True}

    def _send_payment_link(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {"status": "sent"}

    def _log_call_outcome(self, _args: dict[str, Any]) -> dict[str, Any]:
        return {"stored": True, "test_data": True}

    def set_lead_id(self, lead_id: str) -> None:
        self.lead_id = lead_id


class FakeInboundClient:
    """Inbound-Webhook im Browser-Test: Nummer unbekannt, Suche nach „Test“ findet einen Lead,
    sonst wird ein fiktiver Lead angelegt. Gleiche Antwortform wie n8n."""

    LEAD = {
        "lead_id": "recWEBTEST00001",
        "match": "name",
        "firma": "TEST Musterbau GmbH",
        "ansprechpartner": "Herr Test",
        "status": "reached",
        "dnc": False,
        "anrufhistorie": ["25.11. · outbound · Rückruf vereinbart (TEST)"],
        "anzeigen_titel": "Bauleiter (m/w/d)",
        "anzeigen_text": TEST_AD_TEXT,
        "anzeigen_url": TEST_AD_URL,
    }

    def __init__(self, *, call_id: str, hormones: bool = False) -> None:
        self.call_id = call_id
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.hormones = hormones

    async def aclose(self) -> None:
        return None

    async def call(self, tool: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        a = dict(args or {})
        self.calls.append((tool, a))
        if tool == "lookup_caller":
            hit = "test" in f"{a.get('firma') or ''} {a.get('name') or ''}".lower()
            return {
                "identified": False,
                "lead_id": None,
                "confirm_needed": True,
                "matches": [self.LEAD] if hit else [],
                "hint": "Testmodus",
                **({"hormones_enabled": True} if self.hormones else {}),
            }
        if tool == "link_inbound_call":
            return {"linked": True, "lead": dict(self.LEAD, match="bestaetigt"), "dnc": False}
        if tool == "create_inbound_lead":
            return {"lead_id": "recWEBTEST00002", "created": True, "existing": False}
        return {}
