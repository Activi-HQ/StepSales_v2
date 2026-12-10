"""Erzeugt die Lead-Workflows unter src/ aus templates/<name>.template.ts.

Bettet lib/lead-core.js (als PRE), config/sources.json und die Suchbegriffe aus
config/berufsfilter.json ein; für den Nachtrag zusätzlich lib/backfill-core.js, für den
TheirStack-Abruf lib/theirstack-core.js und aus config/theirstack.json die Sucheinstellungen
und die Empfänger freier Credits (nicht die Startwerte: die Regeln stehen in Airtable).
Aufruf: python n8n/workflows/scripts/gen_lead_quellen.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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


def render(sources: dict | None = None, template: str = "lead-quellen") -> str:
    tpl = (ROOT / "templates" / f"{template}.template.ts").read_text(encoding="utf-8")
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


if __name__ == "__main__":
    for name in (
        "lead-quellen",
        "leads-aus-firmen",
        "anzeigentext-nachtragen",
        "lead-quellen-theirstack",
    ):
        target = ROOT / "src" / f"{name}.ts"
        target.write_text(render(template=name), encoding="utf-8", newline="\n")
        print(f"geschrieben: {target}")
