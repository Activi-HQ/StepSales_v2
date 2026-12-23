# 01 Überblick: Systeme und Aufrufe

- **Stand:** 2026-12-10. Nachzug am 2026-12-14 auf `main` `450a081`: siehe [README](README.md), „Seit Commit `cb51c8f` auf `main` dazugekommen“. Berichtigungen aus der Gegenprobe am 2026-12-15 auf `main` `24751b8` (#236).
- **Quelle:** Quelltext auf `main`, Commit `cb51c8f`: [`agent/src/stepsales_agent/`](../../agent/src/stepsales_agent/), [`n8n/workflows/src/`](../../n8n/workflows/src/), [`dashboard/src/`](../../dashboard/src/), [`docs/adr/`](../adr/README.md), [`docs/contracts/`](../contracts/).
- **Nicht geprüft:** Was in n8n, Airtable und LiveKit tatsächlich läuft. Siehe [`n8n/workflows/README.md`](../../n8n/workflows/README.md) („Stand in n8n“) und die Tickets #281 und #283.

[Zurück zum Inhalt](README.md)

## Was das System tut

StepSales ruft Firmen an, die eine Stellenanzeige geschaltet haben, und verkauft ihnen zusätzliche Reichweite für diese Anzeige. Den Anruf führt ein deutschsprachiger KI-Sprach-Agent. Er sagt in der Eröffnung, dass ein KI-Assistent spricht.

Der Agent führt nur das Gespräch. Alles andere liegt außerhalb: Wen er anruft, entscheidet n8n. Was er weiß, bekommt er von n8n. Preise und Rabatte rechnet n8n. Die Daten liegen in Airtable. Bezahlt wird über Stripe.

## Bausteine

| Baustein | Aufgabe | Im Repo | Entscheidung |
| --- | --- | --- | --- |
| **LiveKit Cloud** | Laufzeit der Sprach-Agents. Ein Code, zwei Agents, die produktiv vorgesehen sind: `stepsales-gptlive` (Outbound) und `stepsales-inbound` (Inbound). Laut [`deploy.md`](../runbooks/deploy.md) laufen beide bisher im Web-Test-Modus (kein SIP, simulierte Tools). Gemini nur als Non-Production-Deployment | [`agent/`](../../agent/) | [ADR-0002](../adr/0002-livekit-cloud-als-voice-runtime.md), [ADR-0003](../adr/0003-zwei-agents-eine-codebasis.md), [ADR-0021](../adr/0021-inbound-rolle-und-deployments.md) |
| **n8n** (`n8n.activi.io`) | Steuerung: Leads auswählen, Agent starten, Tools der Agentin ausführen, Mails, Rechnungen, Überwachung | [`n8n/workflows/`](../../n8n/workflows/) | [ADR-0004](../adr/0004-airtable-und-n8n-als-system-of-record.md), [ADR-0005](../adr/0005-agent-tools-ueber-einen-n8n-webhook.md), [ADR-0012](../adr/0012-n8n-workflows-idempotenz-und-fail-closed.md) |
| **Airtable** (Base „StepSales“) | Datenspeicher für alles: Leads, Anrufe, Angebote, Zahlungen, Kampagnen, Einstellungen | [`airtable/`](../../airtable/) | [ADR-0004](../adr/0004-airtable-und-n8n-als-system-of-record.md) |
| **Stripe** | Rechnung mit Zahlungsziel und Bezahlseite. Meldet die Zahlung per Webhook | [`n8n/workflows/src/zahlung.ts`](../../n8n/workflows/src/zahlung.ts) | [ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md), [ADR-0018](../adr/0018-rechnung-zahlung-und-onboarding.md), [ADR-0024](../adr/0024-rechnungsversand-durch-stripe.md) |
| **Lead-Lieferanten** | Liefern Stellenanzeigen: TheirStack und Apify. [ADR-0030](../adr/0030-theirstack-als-lieferant.md) sagt: TheirStack wird Lieferant **neben** Apify. Ein Kommentar in Issue #217 vom 2026-12-10 (Entscheidung von Adel) sagt: Apify wird nicht mehr genutzt und bleibt nur als Reserve; alle Lead-Quellen laufen über TheirStack. Der ADR ist auf diesen Stand noch nicht nachgezogen; in einer Datei im Repo steht die Entscheidung nicht. Die Apify-Workflows stehen weiter im Repo | [`n8n/workflows/src/lib/`](../../n8n/workflows/src/lib/), [`n8n/workflows/config/`](../../n8n/workflows/config/) | [ADR-0030](../adr/0030-theirstack-als-lieferant.md), [ADR-0015](../adr/0015-lead-intelligence-architektur.md), [ADR-0014](../adr/0014-lead-pilot-quellen-und-berufsfilter.md) |
| **Dashboard** „Kommandozentrale“ (`vc.activi.io`, auch „Voice Control“) | Sicht auf den Betrieb. Cloudflare Worker hinter Cloudflare Access. Liest Airtable und den Live-Zustand von LiveKit, n8n, Apify und Stripe. Schreibt nur über die Schalter der Karte „Steuerung“ (`POST /api/control`, eigener Schreib-Token): `Config`, `Kampagnen.Status`, `Lead-Regeln.Scraping aktiv` und das Protokoll im `Fehler-Log` ([06 Kampagnen](06-kampagnen.md)) | [`dashboard/`](../../dashboard/) | [ADR-0019](../adr/0019-monitoring-dashboard-und-alerts.md), [ADR-0029](../adr/0029-verwaltung-airtable-interface-und-voice-control.md) |
| **Telefonie** | LiveKit SIP-Trunk, dann FusionPBX, dann sipgate, dann das Ziel | – (Einrichtung: Issue #18) | [ADR-0007](../adr/0007-telefonie-ueber-fusionpbx-und-sipgate.md) |
| **Gmail, Google Calendar, Telegram** | Mails an Kunden und Alarme (Gmail), Zweittermine (Calendar), Alerts und Tagesbericht (Telegram) | Nodes in den Workflows | [ADR-0010](../adr/0010-mail-und-kalender-konfigurierbar.md), [ADR-0019](../adr/0019-monitoring-dashboard-und-alerts.md) |
| **Langfuse** | Tracing der Gespräche über OpenTelemetry, mit Transkripten. Optional: läuft nur, wenn die drei Langfuse-Variablen gesetzt sind | [`telemetry.py`](../../agent/src/stepsales_agent/telemetry.py) | [ADR-0008](../adr/0008-langfuse-tracing-mit-transkripten.md) |
| **Sprachmodell** | GPT-Live über LiveKit Inference oder direkt über OpenAI mit eigenem Schlüssel | [`models.py`](../../agent/src/stepsales_agent/models.py) | [ADR-0013](../adr/0013-gptlive-direkt-ueber-openai.md) |

## Bild: wer wen aufruft

```mermaid
flowchart LR
  subgraph LK["LiveKit Cloud"]
    LKAPI["LiveKit-Server"]
    AOUT["Agent stepsales-gptlive<br/>Outbound"]
    AIN["Agent stepsales-inbound<br/>Inbound"]
  end

  subgraph N8N["n8n"]
    DISP["Dispatcher"]
    TOOLS["Agent-Tools"]
    INB["Inbound"]
    PAY["Zahlung"]
    MAIL["Mail senden"]
    POST["Nach Zahlung"]
    LKEV["LiveKit-Ereignisse"]
    LEADWF["Lead-Workflows"]
    WATCH["Alert, Tagesbericht,<br/>Ergebnisabgleich, Fehler-Stopp"]
  end

  AT[("Airtable<br/>Base StepSales")]
  STRIPE["Stripe"]
  TS["TheirStack"]
  APIFY["Apify"]
  DASH["Dashboard<br/>vc.activi.io"]
  TEL["FusionPBX<br/>und sipgate"]
  FIRMA(["Firma am Telefon"])
  GOOGLE["Gmail und<br/>Google Calendar"]
  TG["Telegram"]
  LF["Langfuse"]

  DISP -->|"CreateDispatch<br/>mit Metadaten"| LKAPI
  LKAPI -->|"Job"| AOUT
  LKAPI -->|"Job"| AIN
  AOUT -->|"SIP-Anruf"| TEL
  TEL --> FIRMA
  TEL -->|"eingehender Anruf"| LKAPI
  AOUT -->|"Tools-Webhook"| TOOLS
  AIN -->|"Tools-Webhook"| TOOLS
  AIN -->|"Inbound-Webhook"| INB
  LKAPI -->|"Webhook<br/>room_finished"| LKEV
  TOOLS -->|"Sub-Workflow"| MAIL
  TOOLS -->|"Sub-Workflow"| PAY
  TOOLS -->|"Sofort-Lauf"| DISP
  LKEV -->|"Sofort-Lauf"| DISP
  POST -->|"Sub-Workflow"| MAIL
  PAY -->|"Rechnung anlegen<br/>und versenden"| STRIPE
  STRIPE -->|"Webhook<br/>invoice.paid"| PAY
  LEADWF -->|"Anzeigen abrufen"| TS
  LEADWF -->|"Anzeigen abrufen"| APIFY
  MAIL --> GOOGLE
  TOOLS -->|"Zweittermin"| GOOGLE
  WATCH --> TG
  WATCH --> GOOGLE
  N8N <-->|"lesen und schreiben"| AT
  DASH -->|"lesen, Schalter schreiben"| AT
  DASH -->|"nur lesen"| LKAPI
  DASH -->|"nur lesen"| N8N
  DASH -->|"nur lesen"| STRIPE
  DASH -->|"nur lesen"| APIFY
  AOUT -->|"Traces"| LF
```

Wichtig am Bild:

- Der Agent hat **keinen** Zugriff auf Airtable. Er spricht nur mit n8n (zwei Webhooks) und mit LiveKit.
- In Airtable schreiben n8n und, nur über die Schalter der Karte „Steuerung“ und die Knöpfe der Karte „Leads in Prüfung“ (#288), das Dashboard (`Config`, `Kampagnen.Status`, `Lead-Regeln.Scraping aktiv`, Prüfung am Lead, Protokoll im `Fehler-Log`). Das Dashboard hat dafür zwei eigene Tokens: einen mit Leserecht und einen Schreib-Token (`AIRTABLE_WRITE_TOKEN`); ohne den Schreib-Token antwortet `/api/control` mit 503.
- Stripe wird nur vom Workflow „Zahlung“ angesprochen.

## Die Aufrufe im Einzelnen

| Von | An | Wie | Wofür | Beschrieben in |
| --- | --- | --- | --- | --- |
| n8n „Dispatcher“ | LiveKit | HTTP `CreateDispatch` mit kurzlebigem Token | Agent in einen Raum schicken, Metadaten des Anrufs mitgeben | [`dispatch-metadata.md`](../contracts/dispatch-metadata.md) |
| Agent (Outbound) | Telefonnetz | LiveKit SIP (`CreateSIPParticipant`) über den Outbound-Trunk | die Firma anrufen | [`main.py`](../../agent/src/stepsales_agent/main.py), [ADR-0011](../adr/0011-anrufablauf-und-dispatch-vertrag.md) |
| Agent (beide) | n8n „Agent-Tools“ | `POST /webhook/stepsales-tools` mit Secret-Header und `Idempotency-Key` | Kanal-Empfehlung, Angebot, Mail, Termin, Rechnung, Ergebnis | [`tools-webhook.md`](../contracts/tools-webhook.md) |
| Agent (Inbound) | n8n „Inbound“ | `POST /webhook/stepsales-inbound` mit demselben Secret | Anrufer einem Lead zuordnen | [`inbound-webhook.md`](../contracts/inbound-webhook.md) |
| LiveKit | n8n „LiveKit-Ereignisse“ | `POST /webhook/stepsales-livekit`, von LiveKit signiert | Anruf ohne Ergebnis auffangen | [03 Workflows](03-workflows.md#livekit-ereignisse) |
| n8n „Agent-Tools“ | n8n „Mail senden“, „Zahlung“, „Dispatcher“ | Sub-Workflow-Aufruf | Mail, Rechnung, freie Leitung sofort neu belegen | [03 Workflows](03-workflows.md) |
| n8n „Zahlung“ | Stripe | HTTP auf die Stripe-API | Kunde, Rechnung, Positionen, Versand | [`zahlung.md`](../contracts/zahlung.md) |
| Stripe | n8n „Zahlung“ | `POST /webhook/stepsales-stripe` | Ereignis `invoice.paid` | [`zahlung.md`](../contracts/zahlung.md) |
| Kunde | n8n „Nach Zahlung“ | Formular `/form/stepsales-angaben?token=…` | Angaben für die Veröffentlichung | [03 Workflows](03-workflows.md#nach-zahlung) |
| n8n Lead-Workflows | TheirStack, Apify | HTTP bzw. Apify-Node | Stellenanzeigen abrufen | [03 Workflows](03-workflows.md#lead-beschaffung) |
| Dashboard | Airtable, LiveKit, n8n, Apify, Stripe | HTTP, lesend; schreibend nur nach Airtable über `POST /api/control` | Zahlen und Live-Zustand anzeigen, Schalter der Karte „Steuerung“ | [`dashboard/README.md`](../../dashboard/README.md), [`dashboard.md`](../runbooks/dashboard.md) |

## Ablauf: ausgehender Anruf

```mermaid
sequenceDiagram
  autonumber
  participant D as n8n Dispatcher
  participant A as Airtable
  participant L as LiveKit
  participant G as Agent
  participant F as Firma
  participant T as n8n Agent-Tools

  D->>A: Config, Leads, Kampagnen und Leitfäden lesen
  D->>A: Lead reservieren
  D->>A: Nach Wartezeit Reservierungen neu lesen
  D->>A: Datensatz in Anrufe anlegen
  D->>L: CreateDispatch mit Metadaten
  L->>G: Job starten
  G->>G: Metadaten prüfen
  G->>F: Anrufen über SIP
  F-->>G: nimmt ab
  loop Im Gespräch
    G->>T: Tool-Aufruf
    T->>A: lesen und schreiben
    T-->>G: Daten oder Ablehnung
  end
  G->>T: Ergebnis speichern
  T->>A: Ergebnis am Anruf, Folgen am Lead
  T-)D: Dispatcher sofort starten
```

Schritt für Schritt:

1. **Auswahl.** Der Dispatcher läuft alle zwei Minuten und zusätzlich sofort nach jedem Anrufende. Er wählt nur, wenn `Config.dial_enabled` genau `true` ist, in den Anrufzeiten, außerhalb der Sperrtage. Er nimmt nur Leads mit laufender Kampagne und gültigem Leitfaden ([06 Kampagnen](06-kampagnen.md)).
2. **Reservierung.** Er liest den Lead frisch, schreibt eine Kennung, wartet einige Sekunden und liest alle Reservierungen neu. Gewählt wird nur, was noch die eigene Kennung trägt und innerhalb der Leitungszahl liegt ([ADR-0020](../adr/0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md)).
3. **Dispatch.** Er legt den Datensatz in `Anrufe` an und ruft LiveKit `CreateDispatch` auf. Der Raumname ist die `call_id`. Die Metadaten tragen Lead, Telefonnummer, Anzeigentext und die Kampagne.
4. **Prüfung im Agent.** Fehlt ein Pflichtfeld oder die Kampagne, beendet der Agent den Job, ohne zu wählen. Solange `STEPSALES_TEST_CALLS_ONLY` nicht `false` ist, nimmt er nur Aufträge mit `test: true` an.
5. **Wählen.** Der Agent ruft selbst über SIP an und erkennt eine Mailbox (dann legt er auf, Ergebnis `voicemail`).
6. **Gespräch.** Die Agentin ruft Tools über den Tools-Webhook auf. n8n entscheidet über Preis, Rabatt, Status und IDs.
7. **Ende.** Die Agentin speichert das Ergebnis mit `log_call_outcome`. Tut sie es nicht, meldet der Code ein technisches Ergebnis. n8n setzt die Folgen am Lead (zum Beispiel DNC oder den nächsten Versuch) und startet den Dispatcher neu.
8. **Auffangnetze.** Kommt gar kein Ergebnis an, greifen „LiveKit-Ereignisse“ (sofort nach Raumende) und „Ergebnisabgleich“ (alle zehn Minuten): Anruf auf `failed`, Lead zur Prüfung gesperrt. Hat der Agent einen Sperrwunsch erkannt, dessen Meldung nicht ankam, trägt „LiveKit-Ereignisse“ die Sperre nach (#532).

## Ablauf: eingehender Anruf

1. Die SIP-Dispatch-Regel legt einen Raum an und schickt `stepsales-inbound` hinein. Der Dispatcher von n8n ist nicht beteiligt.
2. Der Code liest die Nummer des Anrufers und fragt n8n mit `lookup_caller`, **bevor** die Agentin spricht.
3. n8n sucht den Lead, legt den Anruf in `Anrufe` an (Typ `inbound`) und sperrt den Lead für den Dispatcher (`Config.inbound_hold_minutes`).
4. Erkannt: Die Agentin bezieht sich auf den Stand des Leads. Unklar: Sie fragt nach und ruft `link_inbound_call`. Unbekannt: `create_inbound_lead`.
5. Danach gelten dieselben Verkaufs-Tools wie im Outbound, mit derselben `call_id`. Ohne Zuordnung sind sie gesperrt.

Einzelheiten: [`inbound.md`](../runbooks/inbound.md), [`inbound-webhook.md`](../contracts/inbound-webhook.md).

## Ablauf: Angebot, Rechnung, Zahlung, danach

```mermaid
sequenceDiagram
  autonumber
  participant G as Agent
  participant T as n8n Agent-Tools
  participant Z as n8n Zahlung
  participant S as Stripe
  participant A as Airtable
  participant N as n8n Nach Zahlung
  participant K as Kunde

  G->>T: create_offer
  T->>A: Angebot mit Endpreis
  G->>T: save_billing_address
  T->>A: Rechnungsanschrift am Lead
  G->>T: send_payment_link
  T->>Z: Sub-Workflow Create invoice
  Z->>S: Kunde, Rechnung, Positionen, Versand
  Z->>A: Zahlung pending
  S->>K: Rechnung mit Bezahlseite
  K->>S: bezahlt
  S->>Z: Webhook invoice.paid
  Z->>S: Ereignis bei Stripe abfragen
  Z->>A: Zahlung, Angebot und Lead auf paid
  N->>A: Einreichung anlegen
  N->>K: Mail mit Formular-Link
  K->>N: Formular ausfüllen
  N->>A: Antworten speichern
```

Merksätze:

- Den Endpreis rechnet nur n8n. Die Agentin schickt nur, was im Gespräch gesagt wurde.
- `send_payment_link` wirkt nur, wenn `Config.payment_enabled` genau `true` ist und die Rechnungsanschrift am Lead steht.
- **Nur** der Stripe-Webhook setzt `paid` ([ADR-0006](../adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)). Es gibt kein Agent-Tool dafür.
- Die Veröffentlichung der Anzeige macht das Team von Hand. Setzt es die Einreichung auf „veröffentlicht“, schickt „Nach Zahlung“ die Bestätigung und setzt den Lead auf `fulfilled`.

## Ablauf: Lead-Beschaffung

```mermaid
flowchart LR
  LIEF["TheirStack<br/>oder Apify"] -->|"Anzeigen"| IMPORT["Lead-Quellen"]
  IMPORT --> QL[("Quell-Läufe")]
  IMPORT --> FI[("Firmen")]
  IMPORT --> SA[("Stellenanzeigen")]
  FI --> LAF["Leads aus Firmen"]
  SA --> LAF
  REG[("Lead-Regeln<br/>und Kampagnen")] --> LAF
  LAF -->|"neu: Wählbar aus"| LE[("Leads")]
  MENSCH(["Mensch gibt frei"]) -->|"Wählbar an"| LE
  LE --> DISP["Dispatcher"]
```

1. Ein Import-Workflow holt Anzeigen und schreibt `Quell-Läufe`, `Firmen` und `Stellenanzeigen`. Er legt **keine** Leads an.
2. „Leads aus Firmen“ bewertet jede Firma mit der Bibliothek `lead-core` (Pflichtprüfung, Signale, Score, Strategie, Kampagne) und legt Leads an oder aktualisiert sie. Neue Leads sind immer `Wählbar` = aus.
3. Ein Mensch schaltet `Wählbar` an. Erst dann kann der Dispatcher den Lead wählen.

Von Hand startet man „Lead-Quellen (Apify)“, „Leads aus Firmen“ und die Freigabe. Einen Zeitplan haben im Quelltext nur die TheirStack-Workflows: „Lead-Quellen (TheirStack)“ (stündlicher Zeitplan und Webhook, beides nur mit `scraping_enabled` = `true`; der Hand-Start bleibt) und „TheirStack-Import“ (stündlich und täglich). Einzelheiten: [03 Workflows](03-workflows.md).

## Grundsätze, die überall gelten

| Grundsatz | Bedeutung | Quelle |
| --- | --- | --- |
| fail-closed | Bei Fehler oder Zweifel kein Anruf, keine Mail, keine Rechnung. Fehler im Dispatcher schalten das Wählen ab | [ADR-0012](../adr/0012-n8n-workflows-idempotenz-und-fail-closed.md), [`kill-switch.md`](../runbooks/kill-switch.md) |
| Idempotenz | Jeder schreibende Schritt hat einen Schlüssel (`Call-ID`, `Idempotency-Key`, `FU-ID`, Stripe-Event-ID). Eine Wiederholung schreibt nichts doppelt | [ADR-0012](../adr/0012-n8n-workflows-idempotenz-und-fail-closed.md), [`schema.md`](../../airtable/schema.md) Regeln 6 und 12 |
| Der Agent entscheidet nichts Fachliches | Preis, Rabatt, Status, IDs kommen von n8n | [`sales_agent.py`](../../agent/src/stepsales_agent/sales_agent.py), [ADR-0005](../adr/0005-agent-tools-ueber-einen-n8n-webhook.md) |
| Feldnamen sind Schnittstelle | n8n und Dashboard lesen Airtable-Felder per Name. Umbenennen heißt: Workflows und Dashboard ändern | [`schema.md`](../../airtable/schema.md), Kopf und Regel 18 |
| Fremder Text ist Daten | Anzeigentext und Lead-Werte kommen nur bereinigt in einen markierten Datenblock des Prompts, nie als Anweisung | [`prompts.py`](../../agent/src/stepsales_agent/prompts.py), [`dispatch-metadata.md`](../contracts/dispatch-metadata.md) |
| Einstellungen in Airtable | Fast alles Änderbare steht in der Tabelle `Config` und wirkt ohne Deploy | [`schema.md`](../../airtable/schema.md), „Config-Schlüssel“ |
| Live-Schritte nur nach „bestätige“ | Deploy, Aktivieren, echte Anrufe, Stripe live, Schreiben in die Produktions-Base | [`AGENTS.md`](../../AGENTS.md) §4 |

## Ordner im Repo

Die Übersicht der Ordner steht in [`AGENTS.md`](../../AGENTS.md) §3; seit #228 nennt sie auch `docs/kampagnen/`, `docs/lead-intelligence/`, `docs/handbuch/` und diesen Ordner `docs/technik/`.
