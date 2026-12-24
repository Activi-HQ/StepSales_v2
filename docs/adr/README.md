# Architecture Decision Records

Format: [Vorlage](template.md). Neue ADR = nächste freie Nummer. Akzeptieren darf nur der Owner.

| Nr | Titel | Status |
| --- | --- | --- |
| 0001 | [ADRs verwenden](0001-adrs-verwenden.md) | Akzeptiert |
| 0002 | [LiveKit Cloud als Voice-Runtime statt Dograh](0002-livekit-cloud-als-voice-runtime.md) | Akzeptiert (Owner, 2026-11-25) |
| 0003 | [Zwei Agents, eine Codebasis, Modell per Agent-Name](0003-zwei-agents-eine-codebasis.md) | Vorgeschlagen |
| 0004 | [Airtable + n8n als Datenspeicher und Steuerung](0004-airtable-und-n8n-als-system-of-record.md) | Akzeptiert (Owner, 2026-11-25) |
| 0005 | [Agent-Tools über einen authentifizierten n8n-Webhook](0005-agent-tools-ueber-einen-n8n-webhook.md) | Vorgeschlagen |
| 0006 | [Zahlungsstatus nur per Stripe-Webhook](0006-zahlungsstatus-nur-per-stripe-webhook.md) | Vorgeschlagen |
| 0007 | [Telefonie über FusionPBX und sipgate](0007-telefonie-ueber-fusionpbx-und-sipgate.md) | Akzeptiert (Owner, 2026-11-25) |
| 0008 | [Langfuse-Tracing inkl. Transkripten](0008-langfuse-tracing-mit-transkripten.md) | Akzeptiert (Owner, 2026-11-25) |
| 0009 | [Pakete in Airtable, zur Laufzeit geladen](0009-pakete-in-airtable.md) | Vorgeschlagen |
| 0010 | [Mail und Kalender konfigurierbar statt fest verdrahtet](0010-mail-und-kalender-konfigurierbar.md) | Vorgeschlagen |
| 0011 | [Anrufablauf, Dispatch-Vertrag und zwei Deployments](0011-anrufablauf-und-dispatch-vertrag.md) | Vorgeschlagen |
| 0012 | [n8n-Workflows: Aufteilung, Idempotenz, fail-closed](0012-n8n-workflows-idempotenz-und-fail-closed.md) | Vorgeschlagen |
| 0013 | [GPT-Live optional direkt über OpenAI (eigener Key)](0013-gptlive-direkt-ueber-openai.md) | Akzeptiert |
| 0014 | [Lead-Pilot: Quellen und Berufsfilter](0014-lead-pilot-quellen-und-berufsfilter.md) | Vorgeschlagen |
| 0015 | [Lead-Intelligence: Akquise-Architektur und Strategie-Routing](0015-lead-intelligence-architektur.md) | Akzeptiert (Chat 2026-11-30, Bestätigung Denis offen) |
| 0016 | [Wiederwahl bei Nichterreichen (No-Answer-Regel)](0016-wiederwahl-bei-nichterreichen.md) | Akzeptiert (Chat 2026-12-01, Bestätigung durch Merge von #74) |
| 0017 | [Marke StepSales, Vertragspartner Step2Job GmbH](0017-marke-stepsales-vertragspartner-step2job.md) | Akzeptiert (Chat 2026-12-01, Bestätigung durch Merge von #74) |
| 0018 | [Rechnung, Zahlung und Onboarding nach Zahlung](0018-rechnung-zahlung-und-onboarding.md) | Akzeptiert für die fachlichen Entscheidungen (Chat 2026-12-01); Technik offen |
| 0019 | [Monitoring-Dashboard, Alerts und tägliche Prüfung](0019-monitoring-dashboard-und-alerts.md) | Akzeptiert für die Owner-Entscheidungen inkl. Dashboard in zwei Stufen (Chat 2026-12-01); übrige Technik vorgeschlagen |
| 0020 | [Dispatcher füllt sofort nach, Leitungszahl mit Obergrenze](0020-dispatcher-sofort-nachfuellen-und-leitungsgrenze.md) | Vorgeschlagen (Ziel vom Owner entschieden, Technik mit Merge von #59) |
| 0021 | [Inbound als eigene Rolle, GPT-Live produktiv, Gemini als Non-Production-Deployment](0021-inbound-rolle-und-deployments.md) | Akzeptiert (Adel nach Absprache mit Denis, Chat 2026-12-02) |
| 0022 | [Tester, Coach und Regeln für Änderungen am Prompt](0022-tester-coach-und-aenderungsregeln.md) | Akzeptiert für die Owner-Entscheidungen (Chat 2026-12-02, Bestätigung durch Merge von #105; Nachtrag zu #112); Abruf der Transkripte noch nicht ausprobiert |
| 0023 | [Anzeigentext speichern, Anschrift aus der Anzeige, Domain aus der E-Mail-Adresse](0023-anzeigentext-anschrift-und-domain-aus-email.md) | Akzeptiert für die Owner-Entscheidungen (Chat 2026-12-05/06, #149); Feldnamen und Technik mit Merge von #149 |
| 0024 | [Rechnungsversand durch Stripe](0024-rechnungsversand-durch-stripe.md) | Akzeptiert (Denis, Chat 2026-12-05, #141); Absender Option A mit Merge von #142 |
| 0025 | [Rechnungsanschrift wird im Gespräch bestätigt und am Lead gespeichert](0025-rechnungsanschrift-im-gespraech.md) | Akzeptiert (Denis, Chat 2026-12-05, #143); Tool-Weg und Feldnamen mit Merge von #144 |
| 0026 | [Löschfrist für Leads ohne Kauf über Config](0026-loeschfrist-leads-ueber-config.md) | Vorgeschlagen (Entwurf für Denis, #154) |
| 0027 | [Information nach Art. 14 DSGVO für Leads aus Stellenanzeigen](0027-information-nach-art-14.md) | Vorgeschlagen (Entwurf für Denis, #155); Fragen 1, 4 (Ort) und 5 entschieden, Antwort zu Frage 3 zur Prüfung (Denis, 2026-12-15 und 2026-12-22); rechtlich nicht geprüft |
| 0028 | [Kampagnen als Daten, Basis-Prompt im Code](0028-kampagnen-modell.md) | Akzeptiert für die Owner-Entscheidungen (Denis, Chat 2026-12-09, #207); Tabellen und Technik vorgeschlagen |
| 0029 | [Verwaltung über Airtable-Interface, Steuerung über Voice Control](0029-verwaltung-airtable-interface-und-voice-control.md) | Akzeptiert für die Owner-Entscheidungen (Denis, Chat 2026-12-09, #207; ergänzt 2026-12-10 um die Freigabe von Leads in Prüfung, #289); Technik vorgeschlagen; ergänzt 0019 |
| 0030 | [TheirStack als Lieferant – Quelle bleibt das Portal](0030-theirstack-als-lieferant.md) | Akzeptiert für die Owner-Entscheidungen (Denis, Chat 2026-12-09 und 2026-12-10, #250); Abbildung und Weg der Daten vorgeschlagen; erweitert 0014 und 0015 |
| 0031 | [Suchbegriffe monatlich prüfen – Vorschläge mit Freigabe, danach automatische Anpassung](0031-suchbegriffe-vorschlaege-mit-freigabe.md) | Akzeptiert für die Owner-Entscheidungen (Denis, Chat 2026-12-09 und 2026-12-10, #205); Tabellen und Workflow noch nicht angelegt |
| 0032 | [Cognee-GitHub-Quelle zunächst als begrenzten Versuch prüfen](0032-cognee-github-wissensindex.md) | Vorgeschlagen; Verbindung und Ergebnis offen (#310) |
| 0033 | [Hormon-Modul – optionale Gesprächslage, gesteuert vom Backend-Modell](0033-hormon-modul.md) | Akzeptiert für die Owner-Entscheidungen (Denis, Chat 2026-12-13, #360); Werte und Wortlaut vorgeschlagen; standardmäßig aus |
| 0034 | [Plugin „stepsales“ über einen Marketplace im Repo verteilen](0034-plugin-marketplace-im-repo.md) | Akzeptiert (Denis, Sprachchat 2026-12-14, #413); Sync in der Claude-App noch nicht geprüft |
| 0035 | [Transkripte dauerhaft in Cloudflare R2 ablegen und im Dashboard lesbar machen](0035-transkript-ablage-in-r2.md) | Vorschlag (Ablage in R2 und Reiter im Dashboard: Adel, Chat 2026-12-16, #483); Frist, Leserkreis und Hinweis im Gespräch offen (Denis, #4) |
| 0036 | [GPT-Live 1.1 direkt über OpenAI](0036-gpt-live-1-1-direkt-ueber-openai.md) | Akzeptiert (Denis, Chat 2026-12-18, #549, #550); Modell und EU-Plan ersetzt durch ADR-0039 |
| 0037 | [Aufzeichnung von Gesprächen bei LiveKit und Langfuse](0037-aufzeichnung-von-gespraechen.md) | Akzeptiert (Denis, Chat 2026-12-17, #504); Löschfrist 15 Tage bei LiveKit nicht einstellbar, bei Langfuse vom Plan abhängig (#505) |
| 0038 | [Wissensdatenbank Kanäle: Inhalte und Marketing-Aussagen in Airtable, Empfehlung und Suche über zwei Agent-Tools](0038-wissensdatenbank-kanaele.md) | Akzeptiert für die Punkte unter „Entschieden“ (Denis, 2026-12-15, 2026-12-16 und 2026-12-22, #435, #460); Schritte A bis D im Quelltext (#438); offen: Kampagne 2, aktive Kanäle, Prompt |
| 0039 | [GPT-Live 1.2 und gpt-6-luna über den globalen OpenAI-Endpunkt](0039-gpt-live-1-2-und-gpt-6-luna.md) | Akzeptiert (Denis, Chat 2026-12-21, #578, #580); EU-Datenresidenz des Sprachmodells bewusst nicht genutzt |
| 0040 | [Mailanhänge in Cloudflare R2 archivieren](0040-mailanhaenge-in-r2.md) | Vorgeschlagen (Owner, Chat 2026-12-24: ein- und ausgehend, alle Mails, Bucket `stepsales-transkripte`); Erfassungsweg, Frist, Löschung, Zugriff und Rechtsgrundlage offen; nicht umgesetzt |
