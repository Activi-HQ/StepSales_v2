"""Jeder Webhook der n8n-Workflows prüft Secret, Signatur oder Token, bevor er etwas tut (#232).

Geprüft wird der Quelltext unter ``n8n/workflows/src``, kein Aufruf gegen n8n. Die Tabelle
``PUBLIC_ENTRIES`` ist die Liste aller Eingänge, die von außen erreichbar sind. Kommt im Quelltext
ein Webhook oder Formular dazu, das hier fehlt, schlägt ``test_every_public_entry_is_listed`` fehl:
dann zuerst festlegen, wie der Eingang die Echtheit prüft, und ihn mit einem Test hier eintragen.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
from n8n_code import N8N_DIR, SRC_DIR, extract_js, first_json, load_src, run_node

# Datei -> (Art, Pfad, Prüfung). Stand der Sicherheitsprüfung vom 2026-12-10 (SECURITY.md).
PUBLIC_ENTRIES: dict[str, tuple[str, str, str]] = {
    "agent-tools.ts": ("webhook", "stepsales-tools", "header_secret"),
    "inbound.ts": ("webhook", "stepsales-inbound", "header_secret"),
    "livekit-ereignisse.ts": ("webhook", "stepsales-livekit", "jwt_signature"),
    "zahlung.ts": ("webhook", "stepsales-stripe", "event_lookup"),
    "nach-zahlung.ts": ("form", "stepsales-angaben", "link_token"),
    "lead-quellen-theirstack.ts": ("webhook", "stepsales-scraping-start", "header_secret_own"),
    # #245, nur Quelltext: eigenes Secret, nicht das der Agents.
    "kampagnen-import.ts": ("webhook", "stepsales-kampagnen-import", "header_secret_own"),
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
SOURCE_SUFFIXES = {".ts", ".js", ".mjs", ".py"}
HEADER_AUTH = "httpHeaderAuth: newCredential('StepSales Tools Secret')"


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


def test_no_entry_hides_outside_the_workflow_sources() -> None:
    """Vorlagen, Bibliotheken und Skripte neben ``src``: Ein Eingang dort ist nur in Ordnung,
    wenn er zu einer Vorlage gehört, deren erzeugte Datei in ``src`` gelistet und geprüft ist."""
    listed = {key for key, _ in _workflow_sources()}
    for path in sorted(N8N_DIR.rglob("*")):
        rel = path.relative_to(N8N_DIR)
        if "node_modules" in rel.parts or not path.is_file():
            continue
        if path.suffix not in SOURCE_SUFFIXES:
            continue
        if path.is_relative_to(SRC_DIR) and path.relative_to(SRC_DIR).as_posix() in listed:
            continue
        public = _public_types(path.read_text(encoding="utf-8"))
        if not public:
            continue
        generated = path.name.replace(".template.ts", ".ts")
        assert rel.parts[0] == "templates" and generated in PUBLIC_ENTRIES, (
            f"{rel.as_posix()}: Eingang {sorted(set(public))} außerhalb der geprüften Quelltexte"
        )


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


@pytest.mark.parametrize("filename", ["agent-tools.ts", "inbound.ts"])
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
    for name in ("Validate request", "Validate inbound", "Request valid?", "Respond 400"):
        if f"name: '{name}'" in src:
            assert "credentials:" not in _node(src, name), name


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
    assert "jwtAuth: newCredential('StepSales LiveKit (Dispatcher)')" in node
    # Ablauf und Gültigkeitsbeginn des Tokens bleiben geprüft (n8n-Standard: false).
    assert "ignoreExpiration" not in node and "ignoreNotBefore" not in node
    tolerance = re.search(r"clockTolerance: (\d+)", node)
    assert tolerance and int(tolerance.group(1)) <= 60


def test_livekit_failed_checks_lead_nowhere() -> None:
    src = load_src("livekit-ereignisse.ts")
    chain = _chain("livekit-ereignisse.ts")
    # Fehlerausgänge von „Hash body“ und „Verify signature“ sind nicht verdrahtet.
    assert ".onError(" not in chain
    # Verzweigungen gibt es nur nach der Signaturprüfung (#282: „Has call?“, „Lock lead?“).
    assert chain.count("onFalse") == 2
    assert ".to(hasCall.onTrue(updateCall).onFalse(recheckAfterCall))" in chain
    assert ".to(isReserved.onTrue(leadPayload).onFalse(alertPayload))" in chain
    assert chain.index("onFalse") > chain.index(".to(checkSig)")
    # Bis zur bestandenen Prüfung liest und schreibt nichts in Airtable und startet keinen Workflow.
    gate = chain.index(".to(checkSig)")
    for edge in ("findLead", "findCall", "updateLead", "refill", "writeAlert", "recheckAfterCall"):
        assert chain.index(f".to({edge})") > gate, edge
    assert chain.index("onTrue(updateCall)") > gate
    for name in ("LiveKit webhook", "Hash body", "Check event", "Check signature"):
        assert "credentials:" not in _node(src, name), name


def test_livekit_event_without_token_or_hash_is_dropped() -> None:
    code = extract_js(load_src("livekit-ereignisse.ts"), "Check event")
    body = '{"event": "room_finished", "room": {"name": "call-TESTLEAD000001-mabc12xyz"}}'

    def check(headers: dict[str, Any], got: str) -> Any:
        return run_node(
            code,
            nodes={"LiveKit webhook": [{"headers": headers}]},
            input_json={"body_sha256": got},
            binary={"data": body},
        )

    assert check({"authorization": "Bearer eyJ.a.b"}, "abc=") != []
    assert check({}, "abc=") == []
    assert check({"authorization": "Bearer "}, "abc=") == []
    assert check({"authorization": "Bearer eyJ.a.b"}, "") == []


# ---------- Stripe: Event wird bei Stripe abgefragt (kein Header-Secret möglich) ----------


def test_stripe_webhook_trusts_nothing_but_the_event_id() -> None:
    src = load_src("zahlung.ts")
    block = _block("zahlung.ts")
    assert "authentication: 'none'" in block and "httpMethod: 'POST'" in block
    fetch = _node(src, "Stripe: fetch event")
    assert "method: 'GET'" in fetch
    assert 'expr("https://api.stripe.com/v1/events/{{ $json.event_id }}")' in fetch
    assert "nodeCredentialType: 'stripeApi'" in fetch and "credentials: STRIPE" in fetch
    assert "credentials:" not in _node(src, "Parse event")
    assert "credentials:" not in _node(src, "Verify event")


def test_stripe_webhook_rejects_before_any_booking() -> None:
    chain = _chain("zahlung.ts")
    hook = chain[chain.index(".add(stripeWebhook)") : chain.index(".add(daily)")]
    order = ["parseEvent", "isParsed", "fetchEvent", "verify", "isVerified", "whFindPayment"]
    pos = [hook.index(name) for name in order]
    assert pos == sorted(pos)
    # Beide Prüfungen haben einen Ablehnungszweig mit HTTP 400.
    assert hook.count(".onFalse(respond400)") == 2
    assert "responseCode: 400" in _node(load_src("zahlung.ts"), "Respond 400")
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
    out = first_json(run_node(code, input_json={"body": {"id": event_id}}))
    assert out == {"ok": False, "reason": "event_id_invalid"}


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
    # 16 Zufallsbytes aus der Krypto-Schnittstelle, nicht Math.random.
    assert "globalThis.crypto.getRandomValues(new Uint8Array(16))" in src
    assert "Math.random" not in src
    lookup = _node(src, "Form: find submission")
    assert ".replace(/[^a-f0-9]/g, '').slice(0, 64) || 'none'" in lookup
    chain = _chain("nach-zahlung.ts")
    form = chain[chain.index(".add(formStart)") :]
    assert form.index("formSub") < form.index("buildForm") < form.index("isValid")
    assert form.index("isValid") < form.index("formPage") < form.index("saveSub")
    assert ".onFalse(invalid)" in form
