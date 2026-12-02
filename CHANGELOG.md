# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionierung: [SemVer](https://semver.org/lang/de/).

## [Unreleased]

### Added
- LiveKit-Docs-MCP projektweit (#41): `.mcp.json` mit `livekit-docs` (`https://docs.livekit.io/mcp`, Transport `http`, laut [LiveKit-Doku](https://docs.livekit.io/reference/developer-tools/docs-mcp/) geprüft 2026-12-02). AGENTS.md §4 verweist darauf.
- Alerts (#64, ADR-0019), nur Quelltext, in n8n nicht angelegt: Workflow `src/alert.ts` sammelt alle 10 Min. Fehler (Fehler-Log error/critical, Kill-Switch, Gmail-Fehler, Anrufe ohne Ergebnis), ergänzt das Fehler-Log und meldet einmal per E-Mail und Telegram; markiert erst nach erfolgreichem Versand. Config `telegram_chat_id`, `dashboard_url`, `alert_max_items`. 6 Tests.
- Stripe-Zahlung (#20, ADR-0006/0018), nur Quelltext, in n8n nicht angelegt: neuer Workflow `src/zahlung.ts` mit Stripe-Rechnung (Zahlungsziel + Online-Bezahlseite), signaturgeprüftem Webhook (nur `invoice.paid`, Betrag, Modus, Idempotenz) als einzigem Weg zu `paid` und täglichem Abgleich ins Fehler-Log. Vertrag `docs/contracts/zahlung.md`, Runbook `docs/runbooks/stripe-test.md`, 19 Tests. Test-Runner für Code-Nodes kann jetzt `await`, `require('crypto')`, `$env` und Rohdaten.
- Marke in Mails (#66, ADR-0017): alle 10 Mail-Vorlagen in Airtable nennen im Gruß „StepSales, eine Marke der Step2Job GmbH“; Angebot nennt die Step2Job GmbH als Vertragspartner und Rechnungssteller, Zahlungslink als Zahlungsempfänger. Texte versioniert in `airtable/mail-vorlagen.md`, dazu Entwurf der Signatur (bleibt leer bis #70). Test `agent/tests/test_mail_vorlagen.py`.
- Rückruf absichern (#60), nur Quelltext, n8n unverändert und inaktiv: `callback_iso` akzeptiert Zeitpunkt, Tag oder Woche; ohne Uhrzeit Standard `callback_default_time` (10:00), ohne Angabe `callback_default_days` (7); Rückrufe außerhalb der Anrufzeiten wandern ins nächste Fenster. Lead wird nicht mehr gesperrt. Ergebnisabgleich schreibt überfällige Rückrufe ins Fehler-Log. 14 Tests in `agent/tests/test_n8n_callback.py`.
- n8n (#65): Quelle von „StepSales – Inbound“ als `n8n/workflows/src/inbound.ts` übernommen (unveränderter Live-Stand, n8n unverändert und inaktiv). Vertrag `docs/contracts/inbound-webhook.md`, acht Tests in `agent/tests/test_n8n_inbound.py`.
- Dispatcher (#59, ADR-0020), nur Quelltext, n8n unverändert und inaktiv: Sofort-Lauf nach jedem gespeicherten Anrufergebnis (Agent-Tools ruft den Dispatcher auf, der 2-Minuten-Takt bleibt), Obergrenze der Leitungen über `max_parallel_hard_limit` (Standard 3, nie über 20), Reservierung mit Kennung im neuen Feld `Leads.Reservierung` gegen Doppelwahl und gegen mehr Anrufe als Leitungen bei gleichzeitigen Läufen. Dashboard zeigt die wirksame Leitungszahl. Tests dazu in `agent/tests/test_n8n_workflows.py` und `dashboard/test/summary.test.ts`.
- Wiederwahl bei Nichterreichen nach ADR-0016 (#58): je 7-Tage-Zyklus zwei Anruftage (Tag des ersten Versuchs und übernächster Werktag) mit je zwei Versuchen in verschiedenen Zeitfenstern, drei Zyklen, danach Lead `inactive`. Neue optionale Config-Schlüssel `retry_cycles`, `retry_cycle_days`, `retry_day_gap_workdays`, `retry_cycle_windows`, `retry_min_gap_minutes`; `max_attempts` Standard 12. Nur Quelltext, n8n unverändert.
- Airtable (#61): Tabellen „Abfrageliste“ (7 Platzhalter-Fragen, vom Owner pflegbar, ADR-0018) und „Fehler-Log“ (ADR-0019) angelegt; `airtable/schema.md` und `schema.json` nachgezogen. Noch von keinem Workflow genutzt.
- Soll-Plan 2026-12-01 (#74): ADR-0016 (Wiederwahl bei Nichterreichen), ADR-0017 (Marke StepSales, Vertragspartner Step2Job GmbH), ADR-0018 (Rechnung, Zahlung, Onboarding), ADR-0019 (Monitoring, vorgeschlagen). Owner-Entscheidungen 18–25 und Ticket-Zuordnung (#58–#73) in `docs/PLAN.md`. Label `owner:*` in AGENTS.md.
- Sicherheits-Scan im CI (#80): `.github/workflows/security.yml` mit gitleaks, `pip-audit`, `npm audit` und ruff-Regelgruppe `S`; läuft bei Pull Request, Push auf `main` und wöchentlich. Beschreibung in `SECURITY.md`.
- Dashboard „Kommandozentrale“, Stufe 1 (#63): Cloudflare Worker in `dashboard/`, liest nur Airtable (Leitungen, Anrufe, Warteliste, Prüfliste, Angebote, Zahlungen, Fehler-Log). Zugang über Cloudflare Access, Token-Prüfung und Adressliste zusätzlich im Worker. 37 Tests, Runbook `docs/runbooks/dashboard.md`, CI-Workflow `dashboard.yml`. Nicht deployt.
- Dashboard (#86): Design zwischen hell und dunkel umschaltbar, Sprache wählbar (Deutsch, Englisch, Bosnisch) mit Voreinstellung je Person über `ALLOWED_EMAILS` (`adresse=bs`). Server liefert Gründe und Fehler als Codes statt deutscher Texte. Lokaler Start mit `--local-upstream localhost`.
- Dashboard (#63): erster Deploy auf `https://vc.activi.io` am 2026-12-01, geprüft gegen Airtable und die Workers-Logs; Runbook als ausgeführt markiert.
- Dashboard (#63): Adresse `vc.activi.io` als eigene Domain in `dashboard/wrangler.jsonc`, `workers.dev` aus. Cloudflare Access, Zugangsregel und Zugangs-Secrets im Konto des Owners eingerichtet; Runbook mit Stand und Schritten für Airtable-Token und ersten Deploy.
- Owner-Entscheidung (#63): Dashboard in zwei Stufen, erst nur aus Airtable, dann Live-Daten aus LiveKit, n8n und Stripe (#67). ADR-0019 und `docs/PLAN.md` nachgezogen. Kein Code, kein Deploy.
- Claude-Code-Leitplanken (#39): `.claude/settings.json` mit `deny`/`ask`-Regeln für die Freigabe-pflichtigen Aktionen aus AGENTS.md §4. Live-Tests laden `.env` per `uv run --env-file` nur noch für den Testprozess.
- Lead-Pilot (#36): ADR-0014 mit Owner-Entscheidungen (kimeta + meinestadt über Apify, bundesweit) und Berufsfilter aus Indeed Hiring Lab (CC BY 4.0). Filterentwurf `n8n/workflows/config/berufsfilter.json`.
- GPT-Live optional direkt über OpenAI mit eigenem Key: `STEPSALES_GPTLIVE_BACKEND=openai` und `OPENAI_API_KEY` (#30, ADR-0013).
- Agent (#28): menschlichere Sprechweise und aktives Zuhören im Prompt (angelehnt an OpenAI „Prompting GPT-Live“). Pflichtablauf für das Zurücklesen der E-Mail und für das Gesprächsende. DNC-Sicherung im Code (`dnc_guard.py`): Ein ausgesprochener Sperrwunsch wird zu `dnc_requested`, falls das Modell nichts speichert. Automatisches Auflegen nach gespeichertem Ergebnis und 5 s Ruhe (`auto_hangup.py`). Expliziter Eröffnungsanstoß mit KI-Offenlegung. Das Deployment läuft als `stepsales-gptlive`.
- Browser-Testmodus `STEPSALES_WEB_TEST` (#26): kein SIP, kein AMD, simulierte Tools mit fiktiven TEST-Daten, fail-closed gegenüber `LIVEKIT_SIP_OUTBOUND_TRUNK_ID`. Dockerfile für LiveKit Cloud, Runbook `deploy.md`, Sprach-Simulationen `agent/simulations/webtest.yaml`. `stepsales-gemini` in `eu-central` deployt (Web-Test).
- n8n-Workflows auf `n8n.activi.io`, alle inaktiv (#15–#17): Agent-Tools-Webhook, Mail senden, Dispatcher mit Kill-Switch und A/B, Ergebnisabgleich, Follow-up-Sequenz FU1–3, Fehler-Stopp. Quelltexte `n8n/workflows/src/`, ADR-0012, Runbook `kill-switch.md`, Vertragsdetails und Fehlercodes. `schedule_second_call.topic` ist Pflicht (Agent + n8n).
- Agent-Codebasis `agent/` (#11–#14): zwei Varianten (GPT-Live/Gemini) aus einem Code, deutscher Prompt (getrennt Voice/Backend für GPT-Live), 7 Tools gegen n8n-Webhook + EndCallTool, AMD vor dem Gespräch, technischer Ergebnis-Fallback, Zeitlimit, Test-Only-Sperre, Langfuse-Tracing; 50 Unit-Tests, 10 Live-Verhaltenstests.
- Verträge `docs/contracts/` (Dispatch-Metadaten, Tools-Webhook), ADR-0011.
- Airtable-Base „StepSales“ (`appLXW1HK6fe213yO`): 9 Tabellen, Links, Dedupe-Formeln, Config-Startwerte, 10 Mail-Vorlagen, Platzhalter-Pakete, 3 fiktive Test-Leads; Doku `airtable/schema.md` + `schema.json` (#10).
- Projektstruktur: AGENTS.md, ADRs 0001–0009, Issue-/PR-Templates, CODEOWNERS, CONTRIBUTING, SECURITY, Runbook-Ordner.
- Owner-Entscheidungen 11–17 in `docs/PLAN.md`, ADR-0010 (Mail/Kalender konfigurierbar).
- Init: Bauplan, Analyse, Stepsales Agent Pack.

### Tests
- Regression nach #24/#25: E.164-Grenzen, SIP 408, Schema-Vertrag Agent↔Airtable, n8n-Code-Nodes (Kill-Switch, Rabatt, topic, Mail-Idempotenz, Dispatch fail-closed).

### Fixed
- n8n (#58): `src/agent-tools.ts` an die in n8n gespeicherte Version angeglichen (Wiederwahl über `planRetry` mit Zeitfenstern und Wellen, `max_attempts` Standard 5, Agent-Name `stepsales-inbound`). n8n selbst unverändert. Vier neue Tests.
- Agent: Entrypoint auf Modulebene. Als Closure war er nicht picklebar, und jeder Job-Prozess scheiterte in LiveKit Cloud (#26).
- Analyse: Gemini 3.8 Live hat über LiveKit Inference einen EU-Endpoint.
