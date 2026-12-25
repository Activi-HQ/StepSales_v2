"""Jeder Webhook der n8n-Workflows prüft Secret, Signatur oder Token, bevor er etwas tut (#232).

Geprüft wird der Quelltext unter ``n8n/workflows/src``, kein Aufruf gegen n8n. Die Tabelle
``PUBLIC_ENTRIES`` ist die Liste aller Eingänge, die von außen erreichbar sind. Kommt im Quelltext
ein Webhook oder Formular dazu, das hier fehlt, schlägt ``test_every_public_entry_is_listed`` fehl:
dann zuerst festlegen, wie der Eingang die Echtheit prüft, und ihn mit einem Test hier eintragen.
"""

from __future__ import annotations

import hashlib
import hmac
import importlib.util
import json
import re
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from n8n_code import N8N_DIR, NOW, SRC_DIR, extract_js, first_json, load_src, run_node

# Datei -> (Art, Pfad, Prüfung). Stand der Sicherheitsprüfung vom 2026-12-10 (SECURITY.md).
PUBLIC_ENTRIES: dict[str, tuple[str, str, str]] = {
    "agent-tools.ts": ("webhook", "stepsales-tools", "header_secret"),
    "inbound.ts": ("webhook", "stepsales-inbound", "header_secret"),
    "livekit-ereignisse.ts": ("webhook", "stepsales-livekit", "jwt_signature"),
    "zahlung.ts": ("webhook", "stepsales-stripe", "hmac_signature_and_event_lookup"),
    "nach-zahlung.ts": ("form", "stepsales-angaben", "link_token"),
    "lead-quellen-theirstack.ts": ("webhook", "stepsales-scraping-start", "header_secret_own"),
    # #245, nur Quelltext: eigenes Secret, nicht das der Agents.
    "kampagnen-import.ts": ("webhook", "stepsales-kampagnen-import", "header_secret_own"),
    # #258, nur Quelltext: TheirStack kann keinen eigenen Header senden; HMAC über den Rohtext.
    "theirstack-eingang.ts": ("webhook", "stepsales-theirstack-2fbee4dad6b4", "hmac_signature"),
    # #483, nur Quelltext: gleiches Secret wie der Tools-Webhook.
    "transkript-ablegen.ts": ("webhook", "stepsales-transkript", "header_secret"),
}
ENTRY_TYPES = {"n8n-nodes-base.webhook": "webhook", "n8n-nodes-base.formTrigger": "form"}
# Trigger, die niemand von außen aufrufen kann. Jeder andere Trigger-Typ zählt als Eingang.
INTERNAL_TRIGGERS = {
    "n8n-nodes-base.manualTrigger",
    "n8n-nodes-base.scheduleTrigger",
    "n8n-nodes-base.executeWorkflowTrigger",
    "n8n-nodes-base.errorTrigger",
}
# Node-Typ in beliebigen Anführungszeichen: „…Trigger“ oder der Webhook-Node selbst.
TRIGGER_TYPE = re.compile(r"""["'`]((?:@[\w-]+/)?[\w-]+\.(?:\w*Trigger|webhook))["'`]""")
# ".json": Ein Workflow, der als n8n-Export abgelegt würde, trägt seine Trigger ebenfalls.
SOURCE_SUFFIXES = {".ts", ".js", ".mjs", ".py", ".json"}
GENERATOR = N8N_DIR / "scripts" / "gen_lead_quellen.py"
TEMPLATE_SUFFIX = ".template.ts"
HEADER_AUTH = "httpHeaderAuth: newCredential('StepSales Tools Secret')"
# Nodes, die vor dem ersten Airtable-Zugriff prüfen und ablehnen; sie tragen keine Credentials.
VALIDATION_NODES: dict[str, tuple[str, str, str]] = {
    "agent-tools.ts": ("Validate request", "Request valid?", "Respond 400"),
    "inbound.ts": ("Validate inbound", "Request valid?", "Respond 400"),
    "transkript-ablegen.ts": ("Validate transcript", "Anfrage gültig?", "Antwort 400"),
}


def _entries(src: str) -> list[tuple[str, str, str]]:
    """(Art, Pfad, Quelltext des Trigger-Blocks) je Webhook oder Formular in einer Datei."""
    found = []
    for match in re.finditer(r"trigger\(\{\s*type: '([^']+)'", src):
        kind = ENTRY_TYPES.get(match.group(1))
        if kind is None:
            continue
        block = src[match.start() : src.index("\n});", match.start())]
        path = re.search(r"path: '([^']+)'", block)
        assert path, f"Eingang ohne festen Pfad: {block[:120]}"
        found.append((kind, path.group(1), block))
    return found


def _public_types(src: str) -> list[str]:
    """Alle Trigger-Typen, die von außen erreichbar sind – unabhängig von der Schreibweise."""
    return [t for t in TRIGGER_TYPE.findall(src) if t not in INTERNAL_TRIGGERS]


def _checked_entries(src: str, label: str) -> list[tuple[str, str, str]]:
    """Wie ``_entries``, aber mit Gegenzählung: ``_entries`` erkennt nur die übliche Schreibweise
    (``trigger({ type: '…'``). Steht ein Eingang anders im Quelltext, darf er nicht still fehlen."""
    entries = _entries(src)
    public = _public_types(src)
    assert len(entries) == len(public), (
        f"{label}: {len(public)} Eingang-Typ(en) im Quelltext ({sorted(set(public))}), "
        f"aber {len(entries)} erkannt – Schreibweise oder Trigger-Typ prüfen"
    )
    return entries


def _workflow_sources() -> list[tuple[str, str]]:
    """(Schlüssel, Quelltext) aller Workflow-Quelltexte unter ``src``, auch in Unterordnern.
    Schlüssel ist der Pfad relativ zu ``src`` (heute der Dateiname)."""
    return [
        (path.relative_to(SRC_DIR).as_posix(), path.read_text(encoding="utf-8"))
        for path in sorted(SRC_DIR.rglob("*.ts"))
    ]


def _block(filename: str) -> str:
    entries = _checked_entries(load_src(filename), filename)
    assert len(entries) == 1, filename
    return entries[0][2]


def _chain(filename: str) -> str:
    src = load_src(filename)
    return src[src.index("export default") :]


def _node(src: str, name: str) -> str:
    """Quelltext eines Nodes: vom Namen bis zum Ende seines Aufrufs."""
    start = src.index(f"name: '{name}'")
    return src[start : src.index("\n});", start)]


def test_every_public_entry_is_listed() -> None:
    seen: dict[str, tuple[str, str]] = {}
    sources = _workflow_sources()
    assert sources, "keine Workflow-Quelltexte gefunden"
    for key, src in sources:
        entries = _checked_entries(src, key)
        assert len(entries) <= 1, f"{key}: mehr als ein Eingang, Tabelle erweitern"
        if entries:
            seen[key] = entries[0][:2]
    assert seen == {name: entry[:2] for name, entry in PUBLIC_ENTRIES.items()}


def _render_template(name: str) -> str:
    """Was der Generator heute aus ``templates/<name>.template.ts`` erzeugt."""
    spec = importlib.util.spec_from_file_location("gen_lead_quellen", GENERATOR)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.render(template=name)


def _unlisted_entry(rel: Path, text: str, render: Callable[[str], str] | None = None) -> str | None:
    """Grund, warum ein Eingang außerhalb von ``src`` nicht gedeckt ist; ``None`` = in Ordnung.

    Gedeckt ist nur eine Vorlage direkt unter ``templates/``, deren erzeugte Datei in
    ``PUBLIC_ENTRIES`` steht, denselben Eingang trägt und genau dem entspricht, was der Generator
    aus der Vorlage macht. Der Dateiname allein reicht nicht."""
    public = _public_types(text)
    if not public:
        return None
    where = f"{rel.as_posix()}: Eingang {sorted(set(public))}"
    if rel.parts[0] != "templates" or len(rel.parts) != 2 or not rel.name.endswith(TEMPLATE_SUFFIX):
        return f"{where} außerhalb der geprüften Quelltexte"
    name = rel.name[: -len(TEMPLATE_SUFFIX)]
    generated = f"{name}.ts"
    if generated not in PUBLIC_ENTRIES:
        return f"{where} außerhalb der geprüften Quelltexte"
    entries = [e[:2] for e in _checked_entries(text, rel.as_posix())]
    if entries != [PUBLIC_ENTRIES[generated][:2]]:
        return f"{where}: Vorlage trägt {entries}, gelistet ist {PUBLIC_ENTRIES[generated][:2]}"
    target = SRC_DIR / generated
    if not target.is_file():
        return f"{where}: src/{generated} fehlt"
    expected = (render or _render_template)(name)
    if target.read_text(encoding="utf-8").replace("\r\n", "\n") != expected:
        return f"{where}: src/{generated} ist nicht das, was die Vorlage erzeugt"
    return None


def test_no_entry_hides_outside_the_workflow_sources() -> None:
    """Vorlagen, Bibliotheken, Skripte und JSON-Exporte neben ``src``: Ein Eingang dort ist nur in
    Ordnung, wenn er zu einer Vorlage gehört, die die in ``src`` gelistete und geprüfte Datei
    wirklich erzeugt (``_unlisted_entry``)."""
    listed = {key for key, _ in _workflow_sources()}
    for path in sorted(N8N_DIR.rglob("*")):
        rel = path.relative_to(N8N_DIR)
        if "node_modules" in rel.parts or not path.is_file():
            continue
        if path.suffix not in SOURCE_SUFFIXES:
            continue
        if path.is_relative_to(SRC_DIR) and path.relative_to(SRC_DIR).as_posix() in listed:
            continue
        reason = _unlisted_entry(rel, path.read_text(encoding="utf-8"))
        assert reason is None, reason


def test_templates_with_an_entry_are_covered_today() -> None:
    # Gegenprobe: Die Ausnahme für Vorlagen greift heute bei genau diesen beiden Dateien.
    covered = sorted(
        path.name
        for path in (N8N_DIR / "templates").glob(f"*{TEMPLATE_SUFFIX}")
        if _public_types(path.read_text(encoding="utf-8"))
    )
    assert covered == ["kampagnen-import.template.ts", "lead-quellen-theirstack.template.ts"]


WEBHOOK_EXPORT = json.dumps(
    {"nodes": [{"name": "Hook", "type": "n8n-nodes-base.webhook", "parameters": {"path": "x"}}]}
)
WEBHOOK_TEMPLATE = (
    "const hook = trigger({\n  type: 'n8n-nodes-base.webhook',\n"
    "  config: { parameters: { path: '%s' } }\n});\n"
)


@pytest.mark.parametrize(
    ("rel", "text", "reason"),
    [
        # JSON-Export eines Workflows, egal in welchem Ordner
        ("export/fiktiv.json", WEBHOOK_EXPORT, "außerhalb der geprüften Quelltexte"),
        ("src/fiktiv.json", WEBHOOK_EXPORT, "außerhalb der geprüften Quelltexte"),
        # Vorlage ohne gelistete Zieldatei
        (
            "templates/fiktiv.template.ts",
            WEBHOOK_TEMPLATE % "fiktiv",
            "außerhalb der geprüften Quelltexte",
        ),
        # Name passt zu einer gelisteten Datei, aber die Datei ist keine Vorlage
        (
            "templates/kampagnen-import.ts",
            WEBHOOK_TEMPLATE % "stepsales-kampagnen-import",
            "außerhalb der geprüften Quelltexte",
        ),
        (
            "templates/alt/kampagnen-import.template.ts",
            WEBHOOK_TEMPLATE % "stepsales-kampagnen-import",
            "außerhalb der geprüften Quelltexte",
        ),
        # Name passt, aber die Vorlage öffnet einen anderen Pfad als gelistet
        ("templates/kampagnen-import.template.ts", WEBHOOK_TEMPLATE % "fiktiv", "gelistet ist"),
    ],
)
def test_entry_outside_the_sources_is_rejected(rel: str, text: str, reason: str) -> None:
    # Fiktive Dateien, nur als Text: nichts davon liegt im Repo.
    found = _unlisted_entry(Path(rel), text)
    assert found is not None and reason in found, found


def test_template_that_no_longer_matches_its_generated_file_is_rejected() -> None:
    # Echte Vorlage, echter Eingang; nur das Ergebnis des Generators ist hier fiktiv ein anderes.
    rel = Path("templates/kampagnen-import.template.ts")
    text = (N8N_DIR / rel).read_text(encoding="utf-8")
    assert _unlisted_entry(rel, text) is None
    found = _unlisted_entry(rel, text, render=lambda name: _render_template(name) + "// neu\n")
    assert found is not None and "nicht das, was die Vorlage erzeugt" in found


@pytest.mark.parametrize(
    "src",
    [
        # doppelte Anführungszeichen
        'const hook = trigger({\n  type: "n8n-nodes-base.webhook",\n  config: {}\n});',
        # anderes Feld zuerst
        "const hook = trigger({\n  version: 2.2,\n  type: 'n8n-nodes-base.webhook',\n});",
        # ohne Leerzeichen nach dem Doppelpunkt
        "const hook = trigger({\n  type:'n8n-nodes-base.formTrigger',\n});",
        # als Node statt über trigger() angelegt
        "const hook = node({\n  type: 'n8n-nodes-base.webhook',\n});",
        # anderer Trigger mit öffentlicher Adresse, der in ENTRY_TYPES fehlt
        "const hook = trigger({\n  type: 'n8n-nodes-base.telegramTrigger',\n});",
        "const chat = trigger({\n  type: '@n8n/n8n-nodes-langchain.chatTrigger',\n});",
    ],
)
def test_unusual_spelling_of_an_entry_is_noticed(src: str) -> None:
    # Fiktiver Quelltext: _entries erkennt den Eingang nicht, die Gegenzählung schon.
    assert _entries(src) == []
    with pytest.raises(AssertionError, match="Schreibweise oder Trigger-Typ prüfen"):
        _checked_entries(src, "fiktiv.ts")


def test_usual_spelling_and_internal_triggers_pass_the_count() -> None:
    usual = (
        "const hook = trigger({\n  type: 'n8n-nodes-base.webhook',\n"
        "  config: { parameters: { path: 'fiktiv' } }\n});\n"
        "const out = node({ type: 'n8n-nodes-base.respondToWebhook' });"
    )
    assert [e[:2] for e in _checked_entries(usual, "fiktiv.ts")] == [("webhook", "fiktiv")]
    internal = "".join(f"trigger({{ type: '{t}' }});\n" for t in sorted(INTERNAL_TRIGGERS))
    assert _checked_entries(internal, "fiktiv.ts") == []


def test_public_paths_are_unique() -> None:
    paths = [entry[1] for entry in PUBLIC_ENTRIES.values()]
    assert len(paths) == len(set(paths))


# ---------- Header-Secret: Start des TheirStack-Abrufs (#217) ----------


def test_scraping_start_requires_its_own_secret_header() -> None:
    block = _block("lead-quellen-theirstack.ts")
    assert "httpMethod: 'POST'" in block
    assert "authentication: 'headerAuth'" in block
    # Eigenes Secret: wer den Abruf starten darf, darf nicht auch die Agent-Tools aufrufen.
    assert "httpHeaderAuth: newCredential('StepSales Scraping Secret')" in block
    assert "multipleMethods" not in block


def test_scraping_start_validates_before_any_airtable_or_theirstack_node() -> None:
    chain = _chain("lead-quellen-theirstack.ts")
    head = chain[: chain.index(".add(respondAccepted)")]
    gate = (
        ".add(hook)\n  .to(checkRequest)\n"
        "  .to(isValidRequest.onTrue(respondAccepted).onFalse(respond400))\n"
        "  .add(respondAccepted)\n  .to(settings)\n"
    )
    assert gate in chain
    # Der Webhook hat genau einen Ausgang (die Prüfung), und nur der gültige Zweig führt weiter:
    # hook, checkRequest, isValidRequest und respondAccepted stehen nirgends sonst in der Kette.
    wiring = chain[: chain.index(".group(")]
    for var in ("hook", "checkRequest", "isValidRequest", "respondAccepted", "respond400"):
        word = re.compile(rf"\b{var}\b")
        assert len(word.findall(wiring)) == len(word.findall(gate)), var
    assert ".onFalse(respond400)" in head
    src = load_src("lead-quellen-theirstack.ts")
    for name in ("Anfrage prüfen", "Anfrage gültig?", "Antwort 202", "Antwort 400"):
        assert "credentials:" not in _node(src, name), name
    # Der Body wählt nur Regeln aus; Schalter und Schreibmodus kommen allein aus Config.
    assert "theirStackStartRequest(" in _node(src, "Anfrage prüfen")


# ---------- Header-Secret: Agent-Tools und Inbound ----------


@pytest.mark.parametrize("filename", ["agent-tools.ts", "inbound.ts", "transkript-ablegen.ts"])
def test_tool_webhooks_require_the_secret_header(filename: str) -> None:
    block = _block(filename)
    assert "httpMethod: 'POST'" in block
    assert "authentication: 'headerAuth'" in block
    assert HEADER_AUTH in block
    assert "multipleMethods" not in block


@pytest.mark.parametrize(
    ("filename", "trigger", "reject"),
    [
        ("agent-tools.ts", "webhookTrigger", "respondBad"),
        ("inbound.ts", "inboundCall", "respond400"),
    ],
)
def test_tool_webhooks_validate_before_any_airtable_node(
    filename: str, trigger: str, reject: str
) -> None:
    chain = _chain(filename)
    head = chain[: chain.index(".onTrue(")]
    assert f".add({trigger})" in head and ".to(validate)" in head and ".to(isValid" in head
    assert f".onFalse({reject})" in chain
    src = load_src(filename)
    # Feste Liste je Datei: Wird ein Node umbenannt, schlägt der Test fehl, statt nichts zu prüfen.
    for name in VALIDATION_NODES[filename]:
        assert f"name: '{name}'" in src, f"{filename}: Node {name!r} fehlt oder heißt anders"
        assert "credentials:" not in _node(src, name), name


def test_validation_node_list_covers_both_tool_webhooks() -> None:
    assert set(VALIDATION_NODES) == {"agent-tools.ts", "inbound.ts", "transkript-ablegen.ts"}
    for filename, names in VALIDATION_NODES.items():
        chain = _chain(filename)
        src = load_src(filename)
        # Die drei Namen gehören zu den Variablen, die in der Kette vor dem ersten Airtable-Node
        # stehen: validate, isValid und der Zweig für die Ablehnung.
        variables = [
            re.search(rf"const (\w+) = \w+\(\{{[^;]*?name: '{re.escape(n)}'", src) for n in names
        ]
        assert all(variables), filename
        head = chain[: chain.index(".onTrue(")]
        assert [m.group(1) for m in variables[:2]] == ["validate", "isValid"], filename
        assert ".to(validate)" in head and ".to(isValid" in head
        assert f".onFalse({variables[2].group(1)})" in chain


# ---------- Kampagnen-Import: eigenes Header-Secret (#245) ----------


def test_campaign_import_requires_its_own_secret_header() -> None:
    """Der Import schreibt Texte, die später Anweisungen an die Agentin sind (ADR-0028). Das Secret
    der Agents („StepSales Tools Secret“) darf ihn deshalb nicht auslösen können."""
    block = _block("kampagnen-import.ts")
    assert "httpMethod: 'POST'" in block
    assert "authentication: 'headerAuth'" in block
    assert "httpHeaderAuth: newCredential('StepSales Kampagnen-Import Secret')" in block
    assert "multipleMethods" not in block
    assert "StepSales Tools Secret" not in load_src("kampagnen-import.ts")


def test_campaign_import_validates_before_any_airtable_node() -> None:
    src = load_src("kampagnen-import.ts")
    chain = _chain("kampagnen-import.ts")
    head = chain[: chain.index(".onTrue(")]
    assert ".add(importCall)" in head and ".to(validate)" in head and ".to(isValid" in head
    assert ".onFalse(respondBad)" in chain
    for name in ("Anfrage prüfen", "Anfrage gültig?", "Antwort 400"):
        assert "credentials:" not in _node(src, name), name
    code = extract_js(src, "Anfrage prüfen")
    for body in ({}, {"datei": {}}, {"datei": "x", "nur_pruefen": False}, None, "text"):
        out = first_json(run_node(code, input_json={"body": body}))
        assert out["valid"] is False and out["response"]["error"]["code"] == "bad_request"
    # Ohne Body (leerer POST) ebenso.
    out = first_json(run_node(code, input_json={"headers": {}}))
    assert out["valid"] is False
    # Gegenprobe: Eine gültige Anfrage kommt durch, sonst bewiese die Ablehnung oben nichts.
    template = N8N_DIR.parents[1] / "docs" / "kampagnen" / "kampagne.vorlage.json"
    body = {"datei": json.loads(template.read_text(encoding="utf-8"))}
    out = first_json(run_node(code, input_json={"body": body}))
    assert out["valid"] is True and out["nur_pruefen"] is True and "response" not in out


# ---------- LiveKit: signiertes JWT und Prüfsumme des Rohtexts ----------


def test_livekit_webhook_has_no_header_auth_and_relies_on_the_signature() -> None:
    # LiveKit kann keinen eigenen Header mitschicken; die Echtheit kommt aus dem signierten JWT.
    block = _block("livekit-ereignisse.ts")
    assert "authentication:" not in block
    assert "rawBody: true" in block and "httpMethod: 'POST'" in block


def test_livekit_signature_node_verifies_with_the_livekit_secret() -> None:
    node = _node(load_src("livekit-ereignisse.ts"), "Verify signature")
    assert "operation: 'verify'" in node
    assert "algorithm: 'HS256'" in node
    assert "jwtAuth: newCredential('StepSales LiveKit')" in node
    # Ablauf und Gültigkeitsbeginn des Tokens bleiben geprüft (n8n-Standard: false).
    assert "ignoreExpiration" not in node and "ignoreNotBefore" not in node
    tolerance = re.search(r"clockTolerance: (\d+)", node)
    assert tolerance and int(tolerance.group(1)) <= 60


def test_livekit_failed_checks_lead_nowhere() -> None:
    src = load_src("livekit-ereignisse.ts")
    chain = _chain("livekit-ereignisse.ts")
    # Fehlerausgänge von „Hash body“ und „Verify signature“ sind nicht verdrahtet.
    assert ".onError(" not in chain
    # Verzweigungen gibt es nur nach der Signaturprüfung (#282: „Has call?“, „Lock lead?“;
    # #532: „DNC pending?“, „DNC: has lead?“, „DNC: has call?“).
    assert chain.count("onFalse") == 5
    assert ".to(dncPending.onTrue(dncFindCall).onFalse(findLead))" in chain
    assert ".to(hasCall.onTrue(updateCall).onFalse(recheckAfterCall))" in chain
    assert ".to(isReserved.onTrue(leadPayload).onFalse(alertPayload))" in chain
    assert chain.index("onFalse") > chain.index(".to(checkSig)")
    # Bis zur bestandenen Prüfung liest und schreibt nichts in Airtable und startet keinen Workflow.
    gate = chain.index(".to(checkSig)")
    for edge in (
        "findCall", "updateLead", "refill", "writeAlert", "recheckAfterCall", "dncFindLeads",
        "dncDecide", "dncWriteLog",
    ):  # fmt: skip
        assert chain.index(f".to({edge})") > gate, edge
    for branch in ("onTrue(updateCall)", "onFalse(findLead)", "onTrue(dncLockLead)"):
        assert chain.index(branch) > gate, branch
    for name in ("LiveKit webhook", "Hash body", "Check event", "Check signature"):
        assert "credentials:" not in _node(src, name), name


def test_livekit_event_without_token_is_dropped() -> None:
    code = extract_js(load_src("livekit-ereignisse.ts"), "Check event")
    body = '{"event": "room_finished", "room": {"name": "call-TESTLEAD000001-mabc12xyz"}}'

    def check(headers: dict[str, Any]) -> Any:
        return run_node(
            code,
            nodes={"LiveKit webhook": [{"headers": headers}]},
            input_json={},
            binary={"data": body},
        )

    assert check({"authorization": "Bearer eyJ.a.b"}) != []
    assert check({}) == []
    assert check({"authorization": "Bearer "}) == []


# ---------- Stripe: Signatur über den Rohtext, danach Abfrage bei Stripe (#232, M1) ----------

# Verfahren aus der Stripe-Doku „Verify webhook signatures manually“, gelesen am 2026-12-22.
# Secret und Event sind fiktiv.
ST_FILE = "zahlung.ts"
ST_SECRET = "whsec_FIKTIV_nur_fuer_tests"  # noqa: S105
ST_NOW = int(datetime.fromisoformat(NOW).timestamp())
ST_BODY = '{"id": "evt_TEST000000001",  "type": "invoice.paid", "note": "Müller & Söhne"}'


def _st_sig(body: str = ST_BODY, t: int | str = ST_NOW, secret: str = ST_SECRET) -> str:
    return hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()


def _st_run(
    header: Any, body: str | None = ST_BODY, crypto: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Webhook → „Read signature“ → „Sign payload“ (hier in Python) → „Check signature“.

    ``crypto`` ersetzt das Ergebnis des Crypto-Nodes (Fehlerfälle)."""
    src = load_src(ST_FILE)
    headers = {} if header is None else {"stripe-signature": header}
    read = first_json(
        run_node(
            extract_js(src, "Read signature"),
            input_json={"headers": headers, "body": {"id": "evt_NICHTGEPRUEFT1"}},
            binary=None if body is None else {"data": body},
        )
    )
    if crypto is None:
        mac = hmac.new(ST_SECRET.encode(), read["signed_payload"].encode(), hashlib.sha256)
        crypto = {**read, "expected": mac.hexdigest()}
    nodes = {"Read signature": [read]}
    out = first_json(run_node(extract_js(src, "Check signature"), nodes=nodes, input_json=crypto))
    # Die erwartete Signatur und der Rohtext verlassen die Prüfung nicht (Antwort 400 liest $json).
    assert set(out) <= {"valid", "reason"}
    return out


def test_stripe_valid_signature_passes() -> None:
    assert _st_run(f"t={ST_NOW},v1={_st_sig()}") == {"valid": True}


def test_stripe_header_order_and_unknown_entries_do_not_matter() -> None:
    header = f"payload=a25aefc6,v0={'0' * 64},v1={_st_sig()},secret=whsec_***x,t={ST_NOW}"
    assert _st_run(header) == {"valid": True}


@pytest.mark.parametrize("own_first", [True, False])
def test_stripe_one_matching_v1_is_enough_while_the_secret_is_rolled(own_first: bool) -> None:
    sigs = [_st_sig(), _st_sig(secret="whsec_FIKTIV_anderes")]
    if not own_first:
        sigs.reverse()
    assert _st_run(f"t={ST_NOW},v1={sigs[0]},v1={sigs[1]}") == {"valid": True}


@pytest.mark.parametrize(
    "header",
    [
        None,
        "",
        "Unsinn",
        f"t={ST_NOW}",
        f"v1={_st_sig()}",
        f"t=,v1={_st_sig(t='')}",
        f"t=NaN,v1={_st_sig(t='NaN')}",
        f"t=-1,v1={_st_sig(t='-1')}",
        f"t={ST_NOW},t={ST_NOW - 1},v1={_st_sig()}",
        f"t={ST_NOW},v1=",
        f"t={ST_NOW},v1={_st_sig()[:-1]}",
        # Nur v1 zählt (Stripe: Schutz gegen Downgrade)
        f"t={ST_NOW},v0={_st_sig()}",
    ],
)
def test_stripe_missing_or_malformed_signature_is_rejected(header: Any) -> None:
    assert _st_run(header) == {"valid": False, "reason": "signature_missing"}


@pytest.mark.parametrize(
    "header",
    [
        f"t={ST_NOW},v1={_st_sig(secret='whsec_FIKTIV_anderes')}",
        f"t={ST_NOW},v1={_st_sig(body=ST_BODY + ' ')}",
        # Signatur über das neu serialisierte JSON statt über den Rohtext
        f"t={ST_NOW},v1={_st_sig(body=json.dumps(json.loads(ST_BODY)))}",
        # Zeitstempel nachträglich aufgefrischt
        f"t={ST_NOW},v1={_st_sig(t=ST_NOW - 3600)}",
        # Signatur über den Rohtext ohne Zeitstempel
        f"t={ST_NOW},v1={hmac.new(ST_SECRET.encode(), ST_BODY.encode(), 'sha256').hexdigest()}",
    ],
)
def test_stripe_wrong_signature_is_rejected(header: str) -> None:
    assert _st_run(header) == {"valid": False, "reason": "signature_invalid"}


@pytest.mark.parametrize(
    ("offset", "ok"), [(-300, True), (-301, False), (300, True), (301, False), (-86400, False)]
)
def test_stripe_signature_expires_after_five_minutes(offset: int, ok: bool) -> None:
    t = ST_NOW + offset
    want = {"valid": True} if ok else {"valid": False, "reason": "signature_expired"}
    assert _st_run(f"t={t},v1={_st_sig(t=t)}") == want


@pytest.mark.parametrize("body", [None, ""])
def test_stripe_without_a_raw_body_nothing_passes(body: str | None) -> None:
    header = f"t={ST_NOW},v1={_st_sig(body='')}"
    assert _st_run(header, body) == {"valid": False, "reason": "signature_missing"}


@pytest.mark.parametrize(
    "crypto",
    [
        # n8n reicht bei fehlendem Secret die Eingabe durch oder liefert {error: …}
        {"ok": True, "signed_payload": "x"},
        {"error": {"message": "No HMAC secret set in credentials."}},
        {"expected": ""},
        {"expected": None},
        {"expected": "zz"},
    ],
)
def test_stripe_without_a_computed_hmac_nothing_passes(crypto: dict[str, Any]) -> None:
    out = _st_run(f"t={ST_NOW},v1={_st_sig()}", crypto=crypto)
    assert out == {"valid": False, "reason": "signature_unavailable"}


def test_stripe_signature_node_takes_the_secret_from_its_own_credential() -> None:
    src = load_src(ST_FILE)
    block = _block(ST_FILE)
    assert "authentication: 'none'" in block and "httpMethod: 'POST'" in block
    assert "rawBody: true" in block and "responseMode: 'responseNode'" in block
    assert "multipleMethods" not in block
    sign = _node(src, "Sign payload")
    for part in (
        "action: 'hmac'",
        "type: 'SHA256'",
        "binaryData: false",
        "value: expr('{{ $json.signed_payload }}')",
        "dataPropertyName: 'expected'",
        "encoding: 'hex'",
        "credentials: STRIPE_SIGNATURE",
        # Ein Fehler vor der Prüfung darf keinen Fehler-Stopp auslösen; „Check signature“ lehnt ab.
        "onError: 'continueRegularOutput'",
    ):
        assert part in sign, part
    assert (
        "const STRIPE_SIGNATURE = { crypto: newCredential('StepSales Stripe Webhook Test') };"
        in src
    )
    # Kein Secret im Quelltext und keins über Server-Variablen.
    assert not re.search(r"whsec_[A-Za-z0-9]", src) and "$env" not in src


def test_stripe_signatures_are_compared_in_constant_time() -> None:
    code = extract_js(load_src(ST_FILE), "Check signature")
    assert "d |= a.charCodeAt(i) ^ b.charCodeAt(i)" in code
    # Kein Abbruch beim ersten Treffer und kein direkter Vergleich mit der erwarteten Signatur.
    assert ".some(" not in code and ".includes(" not in code
    assert not re.search(r"===\s*expected|expected\s*===", code)


def test_stripe_event_is_still_fetched_from_stripe_as_second_check() -> None:
    src = load_src(ST_FILE)
    fetch = _node(src, "Stripe: fetch event")
    assert "method: 'GET'" in fetch
    assert 'expr("https://api.stripe.com/v1/events/{{ $json.event_id }}")' in fetch
    assert "nodeCredentialType: 'stripeApi'" in fetch and "credentials: STRIPE" in fetch
    for name in ("Read signature", "Check signature", "Parse event", "Verify event"):
        assert "credentials:" not in _node(src, name), name


def test_stripe_webhook_rejects_before_any_request_or_booking() -> None:
    chain = _chain(ST_FILE)
    hook = chain[chain.index(".add(stripeWebhook)") : chain.index(".add(daily)")]
    # Ein einziger Weg: Der Webhook führt nur in die Signaturprüfung, und nur ihr gültiger
    # Ausgang führt zur Abfrage bei Stripe.
    gate = (
        ".add(stripeWebhook)\n  .to(readSignature.to(signPayload.to(checkSignature.to(isSigned\n"
        "    .onTrue(parseEvent.to(isParsed\n"
    )
    assert hook.startswith(gate)
    for name in ("readSignature", "signPayload", "checkSignature", "isSigned", "parseEvent"):
        assert len(re.findall(rf"\b{name}\b", chain)) == 1, name
    order = ["isSigned", "parseEvent", "isParsed", "fetchEvent", "verify", "isVerified"]
    pos = [hook.index(name) for name in [*order, "whFindPayment"]]
    assert pos == sorted(pos)
    # Alle drei Prüfungen haben einen Ablehnungszweig mit HTTP 400.
    assert hook.count(".onFalse(respond400)") == 3
    src = load_src(ST_FILE)
    assert "responseCode: 400" in _node(src, "Respond 400")
    assert "leftValue: expr('{{ $json.valid }}')" in _node(src, "Signature valid?")
    for name in ("whUpdatePayment", "whUpdateOffer", "whUpdateLead", "whLog"):
        assert hook.index(name) > hook.index("isVerified"), name


@pytest.mark.parametrize(
    "event_id",
    [
        "",
        "evt_",
        "evt_short",
        "evt_TEST000000001/../../customers",
        "evt_TEST000000001?expand[]=data",
        "evt_TEST000000001#x",
        "evt_" + "A" * 65,
        " evt_TEST000000001",
        ["evt_TEST000000001"],
        {"id": "evt_TEST000000001"},
    ],
)
def test_stripe_event_id_cannot_change_the_request_to_stripe(event_id: Any) -> None:
    code = extract_js(load_src("zahlung.ts"), "Parse event")
    raw = f"{ST_NOW}." + json.dumps({"id": event_id})
    out = first_json(run_node(code, nodes={"Read signature": [{"signed_payload": raw}]}))
    assert out == {"ok": False, "reason": "event_id_invalid"}


def test_stripe_event_id_comes_from_the_signed_text() -> None:
    code = extract_js(load_src("zahlung.ts"), "Parse event")
    nodes = {
        "Read signature": [{"signed_payload": f"{ST_NOW}.{ST_BODY}"}],
        "Stripe event": [{"body": {"id": "evt_NICHTGEPRUEFT1"}}],
    }
    out = first_json(run_node(code, nodes=nodes, input_json={"valid": True}))
    assert out == {"ok": True, "event_id": "evt_TEST000000001"}


def test_stripe_event_must_be_the_one_stripe_returned() -> None:
    code = extract_js(load_src("zahlung.ts"), "Verify event")
    asked = {"Parse event": [{"ok": True, "event_id": "evt_TEST000000001"}]}
    for status in (401, 403, 404, 429, 500):
        res = {"statusCode": status, "body": {"id": "evt_TEST000000001", "data": {"object": {}}}}
        out = first_json(run_node(code, input_json=res, nodes=asked))
        assert out == {"valid": False, "reason": "event_not_found"}, status


# ---------- Formular „Angaben“: Zugang nur mit dem Token aus der Mail ----------

SUBMISSION = {
    "id": "recEINR0000000001",
    "Token": "ab" * 16,
    "Status": "offen",
    "Lead": ["recTESTLEAD000001"],
    "Testdaten": True,
}
QUESTION = {"id": "recQ00000000001", "Frage": "Stellentitel", "Reihenfolge": 10, "Typ": "text_kurz"}


def _form(token: Any, submissions: list[dict[str, Any]]) -> dict[str, Any]:
    code = extract_js(load_src("nach-zahlung.ts"), "Build form")
    nodes = {
        "Form start": [{"token": token}],
        "Form: find submission": submissions or [{}],
        "Form: find questions": [QUESTION],
    }
    return first_json(run_node(code, nodes=nodes))


def test_form_opens_only_with_the_exact_token() -> None:
    assert _form(SUBMISSION["Token"], [dict(SUBMISSION)])["ok"] is True
    for token in ("", None, "ab" * 15, "cd" * 16, "' OR 1=1 OR '", "{Token}"):
        out = _form(token, [dict(SUBMISSION)])
        assert out["ok"] is False and "ungültig" in out["message"], token


def test_form_never_falls_back_to_another_submission() -> None:
    # Liefert die Suche trotz fremdem Token einen Datensatz, darf er nicht verwendet werden.
    other = dict(SUBMISSION, id="recEINR0000000002", Token="cd" * 16)
    out = _form(SUBMISSION["Token"], [other])
    assert out["ok"] is False and "sub_id" not in out


def test_form_token_is_random_and_cleaned_before_the_lookup() -> None:
    src = load_src("nach-zahlung.ts")
    # Zufall aus dem Crypto-Node von n8n (32 Hex-Zeichen), nicht Math.random und nicht aus
    # einem Code-Node: Dort fehlt globalThis.crypto, der Planer brach daran ab (#62, 186995).
    gen = _node(src, "Generate token")
    assert "action: 'generate', encodingType: 'hex', stringLength: 32" in gen
    assert "dataPropertyName: 'Token'" in gen
    head = src[: src.index("name: 'Generate token'")].rsplit("node({", 1)[1]
    assert "type: 'n8n-nodes-base.crypto'" in head
    code = src.replace("kein globalThis.crypto", "")
    assert "Math.random" not in code and "globalThis.crypto" not in code
    # Jede neue Einreichung läuft durch den Crypto-Node, bevor sie angelegt wird.
    assert ".onTrue(genToken.to(createSubs.to(mailStage)))" in src
    lookup = _node(src, "Form: find submission")
    assert ".replace(/[^a-f0-9]/g, '').slice(0, 64) || 'none'" in lookup
    chain = _chain("nach-zahlung.ts")
    form = chain[chain.index(".add(formStart)") :]
    assert form.index("formSub") < form.index("buildForm") < form.index("isValid")
    assert form.index("isValid") < form.index("formPage") < form.index("saveSub")
    assert ".onFalse(invalid)" in form


# ---------- TheirStack: HMAC-SHA256 über den Rohtext (#258) ----------

# Testwerte aus der TheirStack-Doku „Verify webhook signatures“, gelesen am 2026-12-11.
TS_DOC_SECRET = "It's a Secret to Everybody"
TS_DOC_BODY = "Hello, World!"
TS_DOC_SIGNATURE = "sha256=757107ea0eb2509fc211221cce984b8a37570b6d7586c22c46f4379c8b043e17"
TS_FILE = "theirstack-eingang.ts"


def _ts_hmac(secret: str, body: str) -> str:
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def _ts_check(headers: dict[str, Any], body_hmac: str, body: str) -> dict[str, Any]:
    """„Check signature“ wie in n8n: body_hmac aus dem Crypto-Node, Rohtext aus „Read body“.

    Bewusst ohne Binary: Der Crypto-Node davor gibt es nicht weiter (#532)."""
    code = extract_js(load_src(TS_FILE), "Check signature")
    return first_json(
        run_node(
            code,
            nodes={"TheirStack webhook": [{"headers": headers}], "Read body": [{"text": body}]},
            input_json={"body_hmac": body_hmac},
        )
    )


def _ts_deliver(headers: dict[str, Any], body: str | None) -> dict[str, Any] | None:
    """Eine Zustellung in der Reihenfolge des Quelltexts bis vor „Signatur gültig?“.

    Der Crypto-Node ist nachgebildet wie in n8n: Er rechnet über das Binary und gibt es nicht
    weiter. ``None`` = sein Fehlerausgang (kein Binary)."""
    src = load_src(TS_FILE)
    chain = _chain(TS_FILE)
    names = dict(re.findall(r"const (\w+) = node\(\{.*?name: '([^']+)'", src, flags=re.DOTALL))
    data: dict[str, Any] = {"headers": headers, "body": {}}
    done = {"TheirStack webhook": [data]}
    binary = None if body is None else {"data": body}
    for const in re.findall(r"\.to\((\w+)\)", chain[: chain.index(".to(isValid")]):
        name = names[const]
        if "n8n-nodes-base.crypto" in src[src.index(f"const {const} = node(") :][:80]:
            if binary is None:
                return None
            data, binary = {**data, "body_hmac": _ts_hmac(TS_DOC_SECRET, binary["data"])}, None
        else:
            item = run_node(extract_js(src, name), nodes=done, input_json=data, binary=binary)[0]
            data, binary = item["json"], item.get("binary")
        done[name] = [data]
    return data


def test_theirstack_genuine_delivery_passes_although_crypto_drops_the_binary() -> None:
    raw = '{"id": 7, "type": "job.new",  "payload": {"id": 900001, "ort": "Köln"}}'
    good = {"x-theirstack-signature-256": "sha256=" + _ts_hmac(TS_DOC_SECRET, raw)}
    out = _ts_deliver(good, raw)
    assert out is not None and out["valid"] is True, out
    assert out["event_id"] == "7" and out["body"] == raw
    # Falsch signiert: abgelehnt, und der Rohtext geht nicht weiter.
    bad = _ts_deliver({"x-theirstack-signature-256": TS_DOC_SIGNATURE}, raw)
    assert bad is not None and bad["valid"] is False and "body" not in bad and "text" not in bad
    # Ohne Body scheitert „Sign body“; der Fehlerausgang führt zu 403.
    assert _ts_deliver(good, None) is None


def test_theirstack_doc_example_gives_the_documented_signature() -> None:
    # Die Rechnung des Crypto-Nodes (HMAC-SHA256, Hex) ergibt mit den Doku-Werten den Doku-Wert.
    assert "sha256=" + _ts_hmac(TS_DOC_SECRET, TS_DOC_BODY) == TS_DOC_SIGNATURE


def test_theirstack_webhook_has_no_header_auth_and_keeps_the_raw_body() -> None:
    block = _block(TS_FILE)
    assert "authentication: 'none'" in block and "httpMethod: 'POST'" in block
    assert "rawBody: true" in block and "responseMode: 'responseNode'" in block
    assert "multipleMethods" not in block


def test_theirstack_signature_is_an_hmac_with_its_own_secret() -> None:
    src = load_src(TS_FILE)
    sign = _node(src, "Sign body")
    for part in (
        "action: 'hmac'",
        "type: 'SHA256'",
        "binaryData: true",
        "binaryPropertyName: 'data'",
        "encoding: 'hex'",
        "credentials: SECRET",
    ):
        assert part in sign, part
    assert "const SECRET = { crypto: newCredential('StepSales TheirStack Webhook Secret') };" in src
    # Nicht das Secret der Agents und nicht der API-Schlüssel von TheirStack, gleich in welcher
    # Schreibweise (Graphify, PR #349): die einzigen Credentials sind dieses Secret und Airtable.
    creds = set(re.findall(r"newCredential\(\s*['\"`]([^'\"`]+)['\"`]", src))
    assert creds == {"StepSales TheirStack Webhook Secret", "StepSales Airtable"}
    assert "httpHeaderAuth" not in src and "StepSales Tools Secret" not in src


def test_theirstack_correct_signature_with_the_doc_values_passes() -> None:
    hex_ = _ts_hmac(TS_DOC_SECRET, TS_DOC_BODY)
    out = _ts_check({"x-theirstack-signature-256": TS_DOC_SIGNATURE}, hex_, TS_DOC_BODY)
    assert out["valid"] is True
    # Signiert, aber kein JSON: wird mit Schlüssel aus der Prüfsumme gespeichert, nicht verworfen.
    assert out["event_id"] == "hmac-" + hex_[:32] and out["event_type"] == "unlesbar"
    assert out["body"] == TS_DOC_BODY


@pytest.mark.parametrize(
    "header",
    [
        None,
        "",
        "sha256=",
        TS_DOC_SIGNATURE[:-1] + "0",
        TS_DOC_SIGNATURE.replace("sha256=", "sha1="),
        TS_DOC_SIGNATURE.replace("sha256=", ""),
        "sha256=" + _ts_hmac("falsches Secret", TS_DOC_BODY),
        "sha256=" + _ts_hmac(TS_DOC_SECRET, TS_DOC_BODY + " "),
    ],
)
def test_theirstack_wrong_signature_is_rejected(header: Any) -> None:
    headers = {} if header is None else {"x-theirstack-signature-256": header}
    out = _ts_check(headers, _ts_hmac(TS_DOC_SECRET, TS_DOC_BODY), TS_DOC_BODY)
    assert out["valid"] is False
    assert "body" not in out and "event_id" not in out


def test_theirstack_signature_is_over_the_raw_text_not_the_parsed_json() -> None:
    raw = '{"id": 7, "type": "job.new",  "payload": {"id": 900001}}'
    compact = json.dumps(json.loads(raw), separators=(",", ":"))
    good = _ts_hmac(TS_DOC_SECRET, raw)
    out = _ts_check({"x-theirstack-signature-256": "sha256=" + good}, good, raw)
    assert out["valid"] is True and out["event_id"] == "7" and out["job_id"] == "900001"
    # Graphify, PR #349: die Art wird erkannt, nicht als „unlesbar“ gespeichert.
    assert out["event_type"] == "job.new"
    # Eine Signatur über das neu serialisierte JSON passt nicht zur Prüfsumme des Rohtexts.
    other = "sha256=" + _ts_hmac(TS_DOC_SECRET, compact)
    assert _ts_check({"x-theirstack-signature-256": other}, good, raw)["valid"] is False


def test_theirstack_without_hmac_nothing_passes() -> None:
    # Fehlt die Prüfsumme (z. B. leerer Body), gilt auch ein „passender“ leerer Header nicht.
    for got in ("", "sha256="):
        assert _ts_check({"x-theirstack-signature-256": got}, "", "")["valid"] is False
    assert _ts_check({"x-theirstack-signature-256": "sha256=zz"}, "zz", "x")["valid"] is False


def test_theirstack_rejects_with_403_before_anything_is_stored() -> None:
    src = load_src(TS_FILE)
    chain = _chain(TS_FILE)
    assert ".to(isValid.onTrue(findEvent).onFalse(respond403))" in chain
    assert ".add(signBody.onError(respond403))" in chain
    assert "responseCode: 403" in _node(src, "Antwort 403")
    # Bis zur bestandenen Prüfung kein Puffer und kein Airtable.
    head = chain[: chain.index(".to(isValid")]
    for name in ("findEvent", "saveEvent", "writeSigLog"):
        assert name not in head, name
    for name in (
        "TheirStack webhook", "Read body", "Sign body", "Check signature", "Signatur gültig?",
    ):  # fmt: skip
        node = _node(src, name)
        assert "airtableTokenApi" not in node and "dataTable" not in node, name
    # Der Fehler-Log-Eintrag kommt erst nach der Antwort und höchstens einmal je Stunde.
    assert (
        chain.index(".add(respond403)")
        < chain.index(".to(sigLog)")
        < chain.index(".to(writeSigLog)")
    )
    assert "$getWorkflowStaticData('global')" in extract_js(src, "Signatur-Fehler")


def test_theirstack_signature_log_is_written_at_most_once_per_hour() -> None:
    """Graphify, PR #349: die Grenze „einmal je Stunde“ am Verhalten prüfen, nicht nur am Text.

    Der Test-Runner kennt ``$getWorkflowStaticData`` nicht; hier wird es nachgebildet und der
    Node dreimal ausgeführt: zweimal in derselben Stunde, einmal in der nächsten.
    """
    code = extract_js(load_src(TS_FILE), "Signatur-Fehler")
    runner = (
        "const store = {};\n"
        "const $getWorkflowStaticData = () => store;\n"
        "const once = async () => { " + code + " };\n"
        "const first = await once();\n"
        "const second = await once();\n"
        "store.sig_error_hour = 'vorige Stunde';\n"
        "const third = await once();\n"
        "return [{ json: { counts: [first.length, second.length, third.length] } }];"
    )
    nodes = {"TheirStack webhook": [{"headers": {"x-theirstack-signature-256": "sha256=00"}}]}
    assert first_json(run_node(runner, nodes=nodes))["counts"] == [1, 0, 1]


def test_theirstack_unreadable_body_is_not_stored() -> None:
    """Graphify, PR #349: passt die Signatur, ist der Rohtext aber leer oder nicht lesbar,
    wird nichts gespeichert (sonst gälte jede Wiederholung als Dublette)."""
    hex_ = _ts_hmac(TS_DOC_SECRET, "")
    out = _ts_check({"x-theirstack-signature-256": "sha256=" + hex_}, hex_, "")
    assert out["valid"] is False and out.get("body_unreadable") is True
    assert "event_id" not in out and "body" not in out
