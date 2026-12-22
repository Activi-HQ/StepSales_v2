"""Erzeugt die Lead-Workflows unter src/ aus templates/<name>.template.ts.

Bettet lib/lead-core.js (als PRE), config/sources.json und die Suchbegriffe aus
config/berufsfilter.json ein; für den Nachtrag zusätzlich lib/backfill-core.js, für den
TheirStack-Abruf lib/theirstack-core.js und aus config/theirstack.json die Sucheinstellungen
und die Empfänger freier Credits (nicht die Startwerte: die Regeln stehen in Airtable); für den
TheirStack-Import aus dem Webhook-Puffer (#258) lib/theirstack-core.js ohne Sucheinstellungen.
Für den Kampagnen-Import (#245) lib/kampagnen-import-core.js, das Schema der Aufnahme-Datei
(docs/kampagnen/kampagne.schema.json) und die Auswahlwerte aus airtable/schema.json.
Aufruf: python n8n/workflows/scripts/gen_lead_quellen.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
# Auswahlfelder, deren Werte der Kampagnen-Import vor dem Schreiben prüft: Schlüssel im Code-Node
# -> (Tabelle, Feld) in airtable/schema.json.
KI_CHOICE_FIELDS = {
    "quellen": ("Lead-Regeln", "Quellen"),
    "einsatz": ("Leitfäden", "Einsatz"),
    "kanal_art": ("Aktionen", "Kanal-Art"),
}


def _template_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")


def terms() -> list[str]:
    cfg = json.loads((ROOT / "config" / "berufsfilter.json").read_text(encoding="utf-8"))
    out: list[str] = []
    for sector in cfg["sektoren"]:
        for term in sector.get("suchbegriffe", []):
            if term not in out:
                out.append(term)
    return out


def kampagne_schema() -> dict:
    path = REPO / "docs" / "kampagnen" / "kampagne.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def ki_choices() -> dict[str, list[str]]:
    schema = json.loads((REPO / "airtable" / "schema.json").read_text(encoding="utf-8"))
    fields = {(t["name"], f["name"]): f for t in schema["tables"] for f in t["fields"]}
    return {key: list(fields[ref]["choices"]) for key, ref in KI_CHOICE_FIELDS.items()}


def ki_datei_feld() -> str:
    """Feld-ID von ``Kampagnen.Aufnahme-Datei``; leer, solange das Feld nicht angelegt ist."""
    schema = json.loads((REPO / "airtable" / "schema.json").read_text(encoding="utf-8"))
    for table in schema["tables"]:
        for field in table["fields"]:
            if (table["name"], field["name"]) == ("Kampagnen", "Aufnahme-Datei"):
                if field["type"] != "multipleAttachments":
                    raise ValueError("Kampagnen.Aufnahme-Datei ist kein Anhangfeld")
                return field["id"]
    return ""


def _kampagnen_import(out: str) -> str:
    """Bettet Bibliothek, Schema und Auswahlwerte für „Kampagnen-Import“ ein (#245).

    Das Schema wird unverändert eingebettet: Die Prüfung im Workflow kann so nicht von der Datei
    abweichen, ohne dass der Test „generierte Datei aktuell“ fehlschlägt.
    """
    import re

    lib = (ROOT / "src" / "lib" / "kampagnen-import-core.js").read_text(encoding="utf-8")
    lib = lib.replace("\r\n", "\n")
    out = out.replace("__KILIB__", _template_escape(lib.rstrip("\n")))
    schema = json.dumps(kampagne_schema(), ensure_ascii=False)
    out = out.replace("__KAMPAGNE_SCHEMA__", _template_escape(schema))
    choices = json.dumps(ki_choices(), ensure_ascii=False)
    out = out.replace("__KI_CHOICES__", _template_escape(choices))
    out = out.replace("__KI_DATEI_FELD__", f"'{ki_datei_feld()}'")
    left = sorted(set(re.findall(r"__[A-Z][A-Z_]*__", out)))
    if left:
        raise ValueError(f"Platzhalter nicht ersetzt in kampagnen-import: {', '.join(left)}")
    return out


def render(sources: dict | None = None, template: str = "lead-quellen") -> str:
    tpl = (ROOT / "templates" / f"{template}.template.ts").read_text(encoding="utf-8")
    if "__KILIB__" in tpl:
        # Der Kampagnen-Import braucht weder lead-core noch Quellen oder Sperrliste.
        return _kampagnen_import(tpl)
    lib = (ROOT / "src" / "lib" / "lead-core.js").read_text(encoding="utf-8").replace("\r\n", "\n")
    if sources is None:
        sources = json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))
    out = tpl.replace("__LIB__", _template_escape(lib.rstrip("\n")))
    backfill = (ROOT / "src" / "lib" / "backfill-core.js").read_text(encoding="utf-8")
    backfill = backfill.replace("\r\n", "\n")
    out = out.replace("__BACKFILL__", _template_escape(backfill.rstrip("\n")))
    out = out.replace("__SOURCES__", _template_escape(json.dumps(sources, ensure_ascii=False)))
    import re

    version = re.search(r"LEAD_CORE_VERSION = '([^']+)'", lib).group(1)
    ids = json.loads(re.search(r"const SOURCES = (\[[^\]]*\])", lib).group(1).replace("'", '"'))
    out = out.replace("__LIB_VERSION__", version)
    out = out.replace("__SOURCE_IDS__", json.dumps(ids))
    out = out.replace("__TERMS__", _template_escape(json.dumps(terms(), ensure_ascii=False)))
    bl = json.loads((ROOT / "config" / "sperrliste.json").read_text(encoding="utf-8"))
    blocklist = {k: bl.get(k, []) for k in ("personaldienstleister", "konzern_verbund")}
    out = out.replace("__BLOCKLIST__", _template_escape(json.dumps(blocklist, ensure_ascii=False)))
    if "__TSLIB__" not in out and "__TS_CONFIG__" not in out and "__TS_VERSION__" not in out:
        # Only the TheirStack workflow needs these files; the others must not depend on them.
        return out
    tslib = (ROOT / "src" / "lib" / "theirstack-core.js").read_text(encoding="utf-8")
    tslib = tslib.replace("\r\n", "\n")
    out = out.replace("__TSLIB__", _template_escape(tslib.rstrip("\n")))
    ts_version = re.search(r"THEIRSTACK_CORE_VERSION = '([^']+)'", tslib).group(1)
    out = out.replace("__TS_VERSION__", ts_version)
    ts_cfg = json.loads((ROOT / "config" / "theirstack.json").read_text(encoding="utf-8"))
    embedded = {k: ts_cfg[k] for k in ("suche", "umlegen_an_kampagnen")}
    out = out.replace("__TS_CONFIG__", _template_escape(json.dumps(embedded, ensure_ascii=False)))
    # A misspelled placeholder must not yield a workflow without its library or settings.
    left = sorted(set(re.findall(r"__[A-Z][A-Z_]*__", out)))
    if left:
        raise ValueError(f"Platzhalter nicht ersetzt in {template}: {', '.join(left)}")
    return out


def agent_tools(src: str) -> str:
    """Setzt den Namensfilter aus lead-core in „Outcome: decide“ (#639): eine Liste, zwei Workflows."""
    import re

    lib = (ROOT / "src" / "lib" / "lead-core.js").read_text(encoding="utf-8").replace("\r\n", "\n")
    parts = []
    for name in (
        "const UMLAUT",
        "function cleanText",
        "function foldUmlauts",
        "const EXCLUSION_PATTERNS",
        "const LEGAL_TITLE_HINT",
        "function blocklistHit",
        "function detectExclusions",
    ):
        # one line ending in ";", or everything up to the closing bracket at the start of a line
        found = re.search(rf"^{name}\b(?:[^\n]*;$|.*?^(?:\}}|\];)$)", lib, re.S | re.M)
        if not found:
            raise ValueError(f"{name} fehlt in lead-core.js")
        parts.append(found.group(0))
    bl = json.loads((ROOT / "config" / "sperrliste.json").read_text(encoding="utf-8"))
    blocklist = {k: bl.get(k, []) for k in ("personaldienstleister", "konzern_verbund")}
    parts.append(f"const EXCLUSION_BLOCKLIST = {json.dumps(blocklist, ensure_ascii=False)};")
    block = _template_escape("\n".join(parts))
    out, n = re.subn(
        r"(// BEGIN generiert [^\n]*\n).*?(// END generiert\n)",
        lambda m: m.group(1) + block + "\n" + m.group(2),
        src,
        flags=re.S,
    )
    if n != 1:
        raise ValueError("Markierung „generiert“ in agent-tools.ts fehlt oder ist doppelt")
    return out


if __name__ == "__main__":
    for name in (
        "lead-quellen",
        "leads-aus-firmen",
        "anzeigentext-nachtragen",
        "lead-quellen-theirstack",
        "kampagnen-import",
        "theirstack-import",
    ):
        target = ROOT / "src" / f"{name}.ts"
        target.write_text(render(template=name), encoding="utf-8", newline="\n")
        print(f"geschrieben: {target}")
    target = ROOT / "src" / "agent-tools.ts"
    target.write_text(agent_tools(target.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    print(f"aktualisiert: {target}")
