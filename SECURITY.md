# Sicherheit

## Secrets

- Nur in `.env` (ignoriert), LiveKit-Cloud-Secrets, n8n-Credentials oder, für das Dashboard, Cloudflare-Worker-Secrets. Nie in Code, Issues, PRs, Chats. Wo welches liegt: Abschnitt „Sicherheits- und Zugriffsprüfung“.
- Geleaktes Secret: sofort beim Anbieter rotieren, alten Wert sperren, Issue mit Label `security` anlegen (ohne den Wert).

## Sicherheitsrelevante Regeln

- Zahlungsstatus nur per Stripe-Webhook ([ADR-0006](docs/adr/0006-zahlungsstatus-nur-per-stripe-webhook.md)). Der Webhook prüft zuerst die Signatur von Stripe und fragt danach das Event bei Stripe ab (Entscheidung Denis, 2026-12-22, 13:30 Uhr: vor den ersten echten Zahlungen; #232, Befund M1). In n8n übernommen seit 2026-12-22 („Zahlung“, veröffentlicht seit 2026-12-23), mit dem richtigen Credential seit 22:35 Uhr; ob das Secret stimmt, zeigt erst eine Test-Zustellung von Stripe.
- **Ein Airtable-Zugang für alle Workflows bleibt im Pilot** (Entscheidung Denis, 2026-12-22, 13:30 Uhr; #232, Befund N7): Alle Airtable-Nodes nutzen „StepSales Airtable“ mit Lese- und Schreibrecht, auch in Workflows, die nur lesen. Folge: Ein Fehler in einem lesenden Workflow könnte schreiben. Ein eigener Nur-Lese-Zugang für diese Workflows folgt nach dem Pilot.
- n8n-Tool-Webhook nur mit Secret-Header ([ADR-0005](docs/adr/0005-agent-tools-ueber-einen-n8n-webhook.md)).
- Agent-Eingaben aus dem Gespräch sind unvertrauenswürdig (Prompt-Injection): n8n validiert jede Eingabe.
- Kill-Switch `Config.dial_enabled`; Fehler stoppen das Wählen (fail-closed).

## Automatische Prüfungen

`.github/workflows/security.yml` läuft bei jedem Pull Request, bei jedem Push auf `main` und montags früh (Issue #80):

| Prüfung | Werkzeug | Was sie findet |
| --- | --- | --- |
| Secret-Scan | gitleaks | eingecheckte Schlüssel, Tokens, Passwörter |
| Abhängigkeiten | `pip-audit` gegen `agent/uv.lock`, `npm audit` gegen `n8n/workflows/package-lock.json` und `dashboard/package-lock.json` | bekannte Sicherheitslücken in verwendeten Paketen |
| Code | ruff, Regelgruppe `S`, auf `agent/src` | riskante Muster im eigenen Code |

**Ausnahme (2026-12-22, [#601](https://github.com/dsactivi-2/StepSales_v2/issues/601)):** `pillow 13.0.0` hat `CVE-2026-137940` (`GHSA-rr9w-vmjp-9cg9`) **ohne veröffentlichten Fix** (OSV: `introduced 0 … last_affected 13.0.0`, kein Pin/Downgrade hilft). Die Lücke ist in `security.yml` mit `--ignore-vuln GHSA-rr9w-vmjp-9cg9` ausgenommen, damit Merges wieder möglich sind. Pillow kommt nur transitiv über `livekit-plugins-openai` (Bild-Helfer) und wird im Repo **nicht** benutzt (kein `import PIL`). **Entfernen, sobald `pillow > 13.0.0` verfügbar ist.** Decision des Owners, 2026-12-22.

`.github/workflows/ci.yml` führt bei jedem Pull Request und bei jedem Push auf `main` die Tests und `ruff` aus (Issue #40). `.github/workflows/dashboard.yml` prüft bei Änderungen unter `dashboard/` zusätzlich Typen und Tests des Dashboards.

Lokal dieselben Befehle wie im Workflow. Der Secret-Scan und der Push-Schutz von GitHub sind aktiv: Die GitHub-API (`security_and_analysis`) meldete am 2026-12-15, 13:20 Uhr `secret_scanning` und `secret_scanning_push_protection` als `enabled` (#467). Am 2026-12-17 nicht erneut gelesen, weil nur ein Konto mit Admin-Recht dieses Feld sieht. GitHub bietet beides kostenlos nur für öffentliche Repos an ([GitHub-Doku](https://docs.github.com/en/code-security/concepts/secret-security/about-alerts)). Wird das Repo privat (siehe „Sichtbarkeit des Repos“ unten), fällt beides weg; so beobachtet am 2026-12-02, 16:39 CET, als das Repo privat gestellt war. Dann bleibt nur der gitleaks-Job oben; er greift erst im Pull Request, nicht schon beim Push.

Fehlalarme des Secret-Scans stehen mit Begründung in `.gitleaksignore`. Dort darf nur stehen, was nachweislich kein Geheimnis ist (bisher: die Airtable-Base-ID in `dashboard/wrangler.jsonc`).

Die Prüfungen sehen nicht in n8n, Airtable oder LiveKit hinein und prüfen keine Geschäftslogik. Ein Fund im Secret-Scan heißt: Schlüssel sofort beim Anbieter rotieren (siehe oben), nicht nur die Zeile löschen – die Historie behält ihn.

## Schutz von `main`

Stand 2026-12-02, 16:38 CET, bei GitHub nachgelesen. Entscheidungen des Owners vom 2026-12-02 (Issue #100, Sichtbarkeit: Issue #108). Eingerichtet hat der Owner den Regelsatz „main schutz“ selbst (Settings → Rules → Rulesets).

| Regel | Einstellung |
| --- | --- |
| Änderungen an `main` | nur per Pull Request |
| Freigabe durch eine zweite Person | nicht nötig (0 Freigaben). Jeder mergt seinen PR selbst |
| Pflichtprüfungen | `Secret-Scan (gitleaks)`, `Abhängigkeiten (pip-audit, npm audit)`, `Code-Prüfung (ruff, Regelgruppe S)`, `Tests und ruff (agent, n8n-Code-Nodes)` |
| Zweig muss vor dem Merge auf dem Stand von `main` sein | nein |
| Force-Push und Löschen von `main` | gesperrt |
| Ausnahmen | keine. Auch der Owner kann die Regel nicht übergehen |
| Copilot-Prüfung | wird je PR einmal automatisch angefordert (nicht bei jedem Push, nicht bei Entwürfen); blockiert keinen Merge |
| Sichtbarkeit des Repos | **öffentlich** (GitHub-API am 2026-12-17, 09:43 Uhr und am 2026-12-15, 13:20 Uhr: `private: false`, `visibility: public`). Entscheidung Denis, 2026-12-15, 15:52 Uhr (#467): öffentlich bis nach dem Pilot (#21), danach privat. Am 2026-12-02 nachmittags war das Repo privat gestellt; seit wann es wieder öffentlich ist, ist im Repo nicht vermerkt. Konto laut Owner auf GitHub Pro |

Was daraus folgt:

- **Rote Prüfung heißt: kein Merge, für niemanden.** Das gilt auch, wenn die Abhängigkeitsprüfung wegen einer neu veröffentlichten Lücke rot wird, ohne dass jemand etwas geändert hat. Dann kommt zuerst ein PR, der die Lücke behebt.
- **Namen der Prüfungen nicht nebenbei ändern.** Die Regel kennt die vier Prüfungen über ihren Namen (das Feld `name` der Jobs in `.github/workflows/security.yml` und `ci.yml`). Wer einen Namen ändert oder einen Job entfernt, blockiert damit jeden PR, auch den eigenen: GitHub wartet dann auf eine Prüfung, die nie läuft. Vorher mit dem Owner abstimmen; er passt den Regelsatz an.
- **Die Dashboard-Prüfung ist bewusst keine Pflicht.** Sie läuft nur bei Änderungen unter `dashboard/` und würde sonst jeden anderen PR blockieren.
- **Notausgang:** Der Owner kann den Regelsatz in den Einstellungen ändern oder abschalten. Niemand sonst.
- **Kein Mensch liest zwingend gegen.** Die Prüfungen finden kaputte Tests, Schlüssel im Code und bekannte Lücken, aber keine fachlichen Fehler. Die Freigaben aus AGENTS.md §4 („bestätige“ des Owners oder von Adel vor Deploy, Aktivieren, Schreiben in Produktions-Airtable) gelten unabhängig davon und werden von GitHub nicht durchgesetzt.
- **Das Repo ist öffentlich: Jeder kann alles lesen, auch die Historie.** Keine echten Leads, Telefonnummern, E-Mail-Adressen, Transkripte oder Schlüssel einchecken (AGENTS.md §7). Was einmal eingecheckt war, bleibt in der Historie und kann kopiert worden sein. Das gilt weiter, wenn das Repo nach dem Pilot privat wird: Privat heißt nicht, dass alles hinein darf.
- **Der Schutz hängt am Tarif.** Regelsätze wirken in privaten Repos nur mit GitHub Pro, Team oder Enterprise Cloud ([GitHub-Doku](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)). Beobachtet am 2026-12-02: Das Repo war schon privat, das Konto noch nicht auf Pro; von spätestens 16:33 bis vor 16:38 CET war `main` ungeschützt (`protected=false`, Regelsatz nicht abrufbar). In dieser Zeit kam kein Commit auf `main`. Läuft der Tarif aus oder schlägt die Zahlung fehl, fällt der Schutz ohne Hinweis weg. Kontrolle: `gh api repos/dsactivi-2/StepSales_v2/branches/main --jq .protected` muss `true` liefern.

## Sicherheits- und Zugriffsprüfung vom 2026-12-10 (Issue #232)

Geprüft von Claude am 2026-12-10, live gelesen zwischen 15:15 und 15:22 Uhr (Europe/Sarajevo). Nur gelesen: nichts abgestellt, keine Rechte, Tokens oder Einstellungen geändert, kein Webhook aufgerufen, kein Secret-Wert gelesen. Befunde nach Schwere, Vorschläge und Folge-Tickets stehen im Kommentar zu Issue #232; hier steht, was dauerhaft gilt.

Quelltext-Stand: Commit `cb51c8f`. `main` war beim Abschluss schon bei `04634f0`; von dort wurde nur die neue Datei `n8n/workflows/src/lead-quellen-theirstack.ts` nachgelesen (manueller Trigger, kein Webhook). Die fünf Dateien mit Webhook oder Formular sind in beiden Ständen gleich.

### Was geprüft wurde

| Bereich | Wie | Ergebnis in einem Satz |
| --- | --- | --- |
| Tokens und Secrets im Repo | am Quelltext gelesen (`.env.example`, `agent/src`, `n8n/workflows/src`, `n8n/workflows/README.md`, `dashboard/`, `docs/runbooks/`); Mustersuche nach Schlüsseln über alle eingecheckten Dateien | kein Secret-Wert gefunden; Namen und Orte in der Tabelle unten |
| Webhooks und Formular | am Quelltext gelesen, je Eingang ein Test in `agent/tests/test_n8n_webhook_auth.py` | alle fünf Eingänge prüfen, bevor sie etwas lesen oder schreiben (seit #217 ein sechster im Quelltext, Tabelle unten); Stripe prüft ohne Signatur (Befund in #232) |
| n8n | live gelesen: Liste der Credentials (Namen, Typen), Zustand der Workflows, Trigger der Webhook-Workflows, „Inbound“ vollständig | aktiv: Alert, Fehler-Stopp, Inbound, Tagesbericht; alle anderen inaktiv, drei archiviert |
| Airtable | live gelesen: Rechte des verbundenen Kontos, Rechte-Sets, Automationen der Base | Konto hat Ersteller-Rechte; keine Rechte-Sets, keine Automationen |
| Cloudflare | live gelesen: Worker `stepsales-dashboard` (Bindings nur mit Namen, Adressen), Access-Anwendung und Regel (ohne Adressen), Rollen der Konto-Mitglieder (ohne Namen) | Worker nur unter `vc.activi.io`, Access davor, Regel mit zwei Adressen; Befund zu den Konto-Mitgliedern in #232 |
| GitHub | live gelesen: Regelsatz „main schutz“, Sichtbarkeit, zuweisbare Konten | Regelsatz aktiv und unverändert gegenüber dem Abschnitt „Schutz von `main`“ |

### Was nicht geprüft wurde

Dafür gab es in der Sitzung kein Werkzeug, oder der Auftrag hat es nicht erlaubt. Das muss Denis oder Adel im jeweiligen System nachsehen; die Liste je System steht in #232.

- Werte und tatsächliche Rechte aller Tokens (Scopes der Airtable-Tokens, Art des Stripe-Schlüssels, Rechte des n8n-API-Schlüssels, des Apify- und des TheirStack-Schlüssels).
- Ob derselbe Wert an zwei Stellen liegt (zum Beispiel ein Token in n8n und im Dashboard).
- Personen mit Zugriff: Airtable-Base (Liste der Mitwirkenden), n8n (Benutzer), LiveKit, Stripe, Telegram-Gruppe, OpenAI, Langfuse, Google-Konto für Gmail und Kalender.
- GitHub: Mitwirkende, Deploy-Keys, Webhooks, Actions-Secrets, installierte Apps (die Schnittstelle der Sitzung sperrt diese Pfade).
- LiveKit Cloud: Schlüssel des Projekts, eingetragene Webhooks, Secrets der Agents, SIP-Trunk.
- Die Zuordnung der Credentials in den inaktiven n8n-Workflows (zuletzt am 2026-12-08 geprüft, siehe `n8n/workflows/README.md`).

### Nachprüfung vom 2026-12-11 (Teil von #232)

Nur lesende Nachprüfung durch Codex, 13:29–13:32 Uhr (Europe/Sarajevo), Repo-Stand `7473410`. Grundlage sind der Befundkommentar in [#232](https://github.com/dsactivi-2/StepSales_v2/issues/232) und der bereits gemergte PR #295. Kein neuer allgemeiner Security-Scan. Keine Rechte, Secrets oder Betriebszustände geändert, keine Secret-Werte oder `.env` gelesen. Credential-Namen (#335) und archivierte Workflows (#337) bleiben außerhalb dieses Durchgangs.

#### H1 Cloudflare: am 2026-12-11 erneut bestätigt, weiterhin offen

Nach Verbindung des Cloudflare API MCP am 2026-12-11 um 14:06 Uhr (Europe/Sarajevo) ausschließlich GET-Aufrufe auf dem Konto mit dem Worker `stepsales-dashboard`. Keine Änderungen und keine Secret-Werte gelesen. Die vorher fehlende Verbindung ist damit verfügbar.

- `GET /accounts/{account_id}/members`: vier akzeptierte Mitglieder, vollständige Seite (4 von 4), keine weiteren Einladungen in dieser Liste. Ein Mitglied hat „Administrator“, eines „Super Administrator - All Privileges“; die beiden anderen haben umfangreiche Rollenlisten, jeweils einschließlich „Super Administrator - All Privileges“ und „Administrator“. Für alle vier liefert `user.two_factor_authentication_enabled` den Wert `false`. Namen und Adressen werden nicht dokumentiert. Das Feld allein belegt keine fehlende MFA bei einem externen Identitätsanbieter.
- `GET /accounts/{account_id}`: `settings.enforce_twofactor=false`, `enforce_twofactor_read_only=false`, `enforce_twofactor_managed_by=null`. Die kontoweite Zwei-Faktor-Pflicht ist nicht eingeschaltet. Ob für einzelne Konten ein externer Identitätsanbieter MFA erzwingt, bleibt eine Frage an Adel oder Denis; Access-Identitätsanbieter sind kein Beleg für den Login der Cloudflare-Kontomitglieder.
- Access für `vc.activi.io`: genau eine gefundene Self-Hosted-Anwendung, Sitzung `24h`, ein erlaubter Identitätsanbieter vom Typ `onetimepin`. Die vollständig gelesene Anwendungspolitik ist eine `allow`-Regel mit zwei E-Mail-Einträgen, leeren `exclude`- und `require`-Listen. Keine zusätzliche MFA-Anforderung in dieser Regel. Die kontoweite Liste der Access-Service-Tokens ist leer (0). Andere Anwendungen und deren Regeln sind nicht Teil dieser Aussage.
- Worker: Custom Domain `vc.activi.io` aktiv; `workers.dev` und Vorschau-Adressen deaktiviert. `DEV_NO_AUTH=false`. Neun Bindings vom Typ `secret_text`: `AIRTABLE_TOKEN`, `ALLOWED_EMAILS`, `APIFY_TOKEN`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `N8N_API_KEY`, `POLICY_AUD`, `STRIPE_API_KEY`, `TEAM_DOMAIN`. `AIRTABLE_WRITE_TOKEN` ist in der gelesenen Binding-Liste nicht vorhanden. Der letzte gelesene Deploy stammt vom 2026-12-14, 15:03 UTC (Version `96a0e429`, gelesen 2026-12-14, 20:00 UTC; Bindings unverändert gegenüber dem Deploy vom 2026-12-10). Der Architektur-Leseaufruf bestätigt Konfiguration, nicht beobachteten Verkehr oder ausschließliche Erreichbarkeit.
- `GET /accounts/{account_id}/tokens`: HTTP 403, Token-Metadaten bleiben ungeprüft. Die geladene API-Spezifikation nennt „Account API Tokens Read“ und „Account API Tokens Write“ als akzeptierte Rechte; die Fehlerhilfe fordert dagegen ausschließlich `account-api-tokens.write`. Es wurden keine Schreibrechte angefordert und kein Full Access eingerichtet. Für diese Liste einen funktionierenden Lesezugriff oder einen anonymisierten Nachweis aus dem Dashboard verwenden.

**Bewertung:** H1 bleibt hoch und offen: vier privilegierte Mitglieder, keine kontoweit erzwungene Zwei-Faktor-Anmeldung; die API meldet für alle vier `false`. Adel hat am 2026-12-11 nach Einsicht in die Mitgliederliste bestätigt, dass alle vier Mitglieder bekannt sind und ihren Zugang behalten sollen. Das bestätigt den Mitgliederbedarf, nicht die Notwendigkeit aller bestehenden Administratorrechte oder eine externe MFA-Durchsetzung; beides bleibt offen. Für Access sind E-Mail-Einmalcode und 24 Stunden erneut belegt; ob das für den geplanten Schreibzugriff genügt, ist separat zu entscheiden.

**Nächster Schritt:** Alle vier Mitglieder bleiben gemäß Adels Entscheidung bestehen. Adel oder Denis klärt die erforderlichen Rollen, weist externe MFA nach oder plant die Einführung der kontoweiten MFA-Pflicht, und entscheidet über Access-Anmeldeverfahren und Sitzungsdauer. Vor einer Umsetzung müssen die konkreten Änderungen prüfbar vorliegen. Jede Änderung von Mitgliedern, Rollen, MFA, Access oder Tokens braucht ein eigenes konkretes „bestätige“. Diese Nachprüfung ändert keinen Zugang.

#### Neu gelesene Evidenz und Grenzen

| Bereich | Lesender Zugriff | Ergebnis und Grenze |
| --- | --- | --- |
| GitHub | `gh api`: `collaborators`, `branches/main`, `rulesets` | Zwei Mitwirkende, Rollen `admin` und `write`; `main` geschützt, Regelsatz „main schutz“ aktiv. Die vollständigen Regeldetails wurden diesmal nicht erneut geprüft. MFA der Konten bleibt ungeprüft. |
| GitHub Actions | `actions/secrets`, `actions/variables`, `environments` | Jeweils 0 auf Repository-Ebene bzw. keine Environments. Das beweist nichts über verfügbare Organisations-Secrets oder automatisch bereitgestellte Tokens. Keine Werte gelesen. |
| GitHub, weitere Zugänge | `keys`, `hooks`, `invitations`, `installation` | Deploy-Keys und Hooks: HTTP 404; für Hooks meldet `gh` fehlenden Scope `admin:repo_hook`. Einladungen: HTTP 403 (Adminrecht fehlt). Installation: HTTP 401 (JWT erforderlich). Keines dieser Ergebnisse beweist eine leere Liste. Installierte Apps und deren Rechte bleiben offen. |
| n8n MCP | `search_projects`, `list_credentials` (Limit 200, 14 Ergebnisse) | Verbindung funktioniert. Kein Projekt namens „StepSales“ gefunden; Teamprojekte nicht freigeschaltet. Alle 14 sichtbaren Credentials liegen in persönlichen Projekten, `isGlobal: false`; die Verbindung hat u. a. `credential:update`, `credential:delete`, `credential:share` und `credential:use`. Damit bleibt die breite Berechtigung aus M5 bestätigt. Nicht global geteilt bedeutet nicht exklusiver Zugriff. Benutzer, Rollen, einzelne Freigaben und Scopes des Dashboard-API-Schlüssels sind nicht geprüft. Credential-Scopes hier sind Rechte der n8n-Verbindung, keine Scopes der darin gespeicherten Provider-Tokens. |
| LiveKit Cloud | `lk` 2.20.1, Projekt `stepsalesv2`, `agent list`, `agent secrets --id …` | Zwei Agents (`stepsales-inbound`, `stepsales-gptlive`), jeweils Deployment `production`. Secrets nur als Namen und Zeitstempel gelesen; keine Werte und keine Funktionsprüfung. Das Deployment-Label belegt keinen Telefonbetrieb. Mitglieder, API-Schlüssel, Webhooks und SIP-Berechtigungen bleiben ungeprüft. |
| Airtable | `get_additional_instructions` | Aufruf liefert „This tool is not available“. Katalogeinträge allein sind kein funktionierender Zugriff. Der historische Ersteller-Zugriff ist diesmal nicht bestätigt; Mitwirkende, Freigaben und Token-Scopes bleiben offen. |
| LiveKit Docs und GitHub-Konnektor | Docs-Übersicht bzw. Profilaufruf | Beide erreichbar. Erreichbarkeit von Dokumentation oder Profil bestätigt keine administrativen Leserechte im jeweiligen Projekt. |

LiveKit-Namen: Beide Agent-Listen enthalten `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `STEPSALES_VARIANT`, `STEPSALES_WEB_TEST` und `STEPSALES_TEST_CALLS_ONLY`. Inbound zusätzlich `STEPSALES_ROLE`; GPT-Live zusätzlich `OPENAI_API_KEY`, `STEPSALES_GPTLIVE_BACKEND`, `STEPSALES_TOOLS_SECRET` und `STEPSALES_VOICE`. `N8N_TOOLS_WEBHOOK_SECRET` steht in keiner der beiden zurückgegebenen Listen, wird aber in `agent/src/stepsales_agent/config.py` gelesen. Das ist eine Abgleichfrage vor echtem Betrieb; aus Namen allein folgt weder ein Laufzeitfehler noch eine erfolgreiche Konfiguration. Kein Secret wurde umbenannt oder gesetzt.

#### Noch benötigte Nachweise

Die Liste „Was nicht geprüft wurde“ bleibt für tatsächliche Token-Rechte und Personenlisten bestehen, außer den oben ausdrücklich nachgeprüften GitHub-Repository-Metadaten, LiveKit-Secret-Namen und Cloudflare-Mitgliedern/Access-/Worker-Metadaten. Für Stripe, Google, Telegram, OpenAI, Langfuse, Apify und TheirStack fehlen weiterhin datierte Nachweise zu Mitgliedern/Rollen, Token-Besitz und minimalen Rechten; zusätzlich gelten die systemspezifischen Fragen aus Abschnitt 5 des Befundkommentars in #232. Keine Werte zum Vergleich mehrfach verwendeter Tokens anfordern. Eine eventuelle Rotation bleibt ein separat freizugebender Betriebsschritt.

#232 bleibt offen: PR #295 hat Dokumentation und Webhook-Tests geliefert; diese Nachprüfung schließt weder H1 noch sämtliche Zugriffslisten oder die Zuordnung aller Befunde zu Folgetickets ab.

### Stand der Befunde am 2026-12-14 (Teil von #232)

Gegen `main` `c9deebe` am Quelltext nachgelesen (Claude, 2026-12-14). Nichts in n8n, Airtable, LiveKit, Cloudflare oder Stripe gelesen oder geändert; der Live-Stand ist der aus den beiden Abschnitten oben. Die Tabelle mit den Schritten je Konto steht im Kommentar vom 2026-12-14 zu [#232](https://github.com/dsactivi-2/StepSales_v2/issues/232).

| Befund | Stand | Wo abzustellen | Wer |
| --- | --- | --- | --- |
| H1 Cloudflare-Konto: Mitglieder, Rollen, Zwei-Faktor | offen, zuletzt am 2026-12-11 live bestätigt | Cloudflare | Denis |
| M1 Stripe-Webhook ohne Signaturprüfung | erledigt im Quelltext (2026-12-22, Entscheidung Denis 13:30 Uhr): Signatur über den Rohtext, danach wie bisher die Abfrage bei Stripe. In n8n übernommen und Credential „StepSales Stripe Webhook Test“ zugeordnet (live gelesen 2026-12-22, 23:52 Uhr), Workflow seit 2026-12-23 veröffentlicht. Offen: eine Test-Zustellung von Stripe und das Credential für live | n8n, Stripe ([Anleitung](docs/runbooks/stripe-test.md#3-webhook-in-stripe)) | Denis oder Adel |
| M2 Stripe-Schlüssel für live, Namen je Modus | teilweise: Der Quelltext nennt seit #335 „StepSales Stripe Test“ wie n8n. Offen: eingeschränkter Schlüssel und Credential für live | Stripe, n8n | Denis, Adel |
| M3 Rotation nach dem Aufbau | Runbook [Zugänge tauschen](docs/runbooks/rotation.md) vorhanden, noch nicht ausgeführt. Rotation weiterhin offen | Repo (Runbook), danach alle Konten | Claude schreibt, Denis und Adel führen aus |
| M4 n8n: Credential-Namen, fremde Credentials im selben Projekt | teilweise: LiveKit und Stripe heißen im Quelltext wie in n8n (#335). Offen: „StepSales Google Calendar“ fehlt in n8n, eigenes Projekt, feste Prüfung der Zuordnung nach jeder Übernahme | n8n | Adel, Denis |
| M5 Rechte der Claude-Verbindungen | offen | n8n, Airtable, Cloudflare, GitHub | Denis |
| M6 Apify: kontoweiter Token | offen | Apify, n8n, Cloudflare | Denis, Adel |
| N1 Kennung des LiveKit-Schlüssels in der README | erledigt: durch einen Verweis ersetzt. Die Historie behält den Wert; er ist kein Geheimnis | Repo | Claude |
| N2 `AGENTS.md` §7 nennt Cloudflare-Worker-Secrets nicht | erledigt (2026-12-22, Entscheidung Denis 13:30 Uhr): als vierter Ort ergänzt | Repo (`AGENTS.md`) | Claude |
| N3 Dispatcher: Zieladresse ungeprüft aus `Config` | erledigt im Quelltext: „Gate“ lässt nur `https://<projekt>.livekit.cloud` zu und bricht sonst ab; das Dashboard zeigt den Fall als Konfigurationsfehler. In n8n übernommen (live gelesen 2026-12-22, 23:52 Uhr) | Repo, danach n8n | Claude, Übernahme Adel |
| N4 LiveKit: ein Secret für Dispatch und Webhook-Signatur | offen | LiveKit, n8n | Adel |
| N5 `setup-uv` in `security.yml` nur mit Tag | erledigt: auf den Commit aus `ci.yml` festgelegt; `agent/tests/test_ci_action_pins.py` prüft alle Workflows | Repo | Claude |
| N6 Formular-Token: Anfang im Fehler-Log, kurze Tokens | erledigt im Quelltext: „Build form“ verlangt 16 bis 64 Hex-Zeichen wie der Planer; im Fehler-Log steht die ID der Einreichung. In n8n übernommen (live gelesen 2026-12-22, 23:52 Uhr) | Repo, danach n8n | Claude, Übernahme Adel |
| N7 Ein Airtable-Token für alles; Workflows ohne Error-Workflow und Timeout | Airtable-Token entschieden (Denis, 2026-12-22): bleibt im Pilot, Nur-Lese-Zugang danach. Error-Workflow und Timeout: „Dispatcher“ hat beides, „Agent-Tools“ nur einen Timeout (30 s), „Zahlung“ und „Nach Zahlung“ haben keins von beiden (live gelesen 2026-12-22, 23:52 Uhr; übrige Workflows nicht gelesen). Die Einstellungen stehen nicht im Quelltext, sie werden in n8n gesetzt | n8n, Airtable | Denis, Adel |

Seit der Prüfung kamen drei Eingänge dazu: der Start des TheirStack-Abrufs (#217), der Kampagnen-Import (#245) und der TheirStack-Eingang (#258). Alle drei prüfen, bevor sie etwas lesen oder schreiben, und stehen mit Tests in der Tabelle „Webhooks und Formular“. Der Schalter für das Hormon-Modul (#360) nutzt den vorhandenen Weg `/api/control` des Dashboards (Access, eigener Ursprung, Schreib-Token) und bringt keinen neuen Eingang.

Ein neuer Befund derselben Art wie N3, niedrig, offen (N8): „Nach Zahlung“ setzt die Adresse des Formulars in der Kundenmail aus `Config.angaben_form_url` zusammen und hängt das Token an. Wer in `Config` schreiben darf, kann die Links damit auf eine fremde Adresse lenken. Ob die Adresse fest sein soll, ist nicht entschieden.

### Tokens und Secrets: Name und Ort

Nur Namen und Orte. „Rechte laut Repo“ ist das, was Quelltext und Runbooks verlangen, nicht das, was der Token wirklich darf.

| Zugang | Name | Ort | Zweck | Rechte laut Repo |
| --- | --- | --- | --- | --- |
| Airtable (n8n) | Credential „StepSales Airtable“ | n8n | alle Airtable-Nodes aller Workflows, lesen und schreiben | nur Base „StepSales“, `data.records:read`, `data.records:write` |
| Airtable (Dashboard, lesend) | `AIRTABLE_TOKEN` | Cloudflare-Worker-Secret | Dashboard liest | nur Base „StepSales“, `data.records:read`; eigener Token, nicht der von n8n |
| Airtable (Dashboard, schreibend) | `AIRTABLE_WRITE_TOKEN` | Cloudflare-Worker-Secret, deployt; Secret gesetzt (Name in Cloudflare gelesen am 2026-12-22) | fünf Schalter im Dashboard (fünfter seit #360) und Freigeben/Ablehnen von Leads in Prüfung (#288; schreibt `Leads` und `Fehler-Log`) | nur Base „StepSales“, lesen und schreiben; eigener Token |
| Start des TheirStack-Abrufs (#217) | Credential „StepSales Scraping Secret“ (Header-Auth, Header `X-StepSales-Secret` laut Auftrag Denis zu #465, 2026-12-15; Wert am 2026-12-17 von Adel erzeugt und am selben Tag einmal ersetzt) | n8n, angelegt und am Webhook-Node gesetzt am 2026-12-17 (#465); der Workflow ist inaktiv | Voice Control oder ein Knopf startet „Lead-Quellen (TheirStack)“ | eigener Wert, nicht der des Tools-Webhooks |
| Tools-Webhook | Credential „StepSales Tools Secret“ (Header `X-StepSales-Secret`) und `N8N_TOOLS_WEBHOOK_SECRET` | n8n und LiveKit-Cloud-Secrets der Agents | Agents rufen „Agent-Tools“ und „Inbound“ auf | ein gemeinsamer Wert für beide Webhooks und alle Agent-Deployments |
| TheirStack-Webhook | Credential „StepSales TheirStack Webhook Secret“ (Typ Crypto) | n8n, angelegt am 2026-12-22 von Denis (#258); derselbe Wert als `secret` im Webhook bei TheirStack | Signatur jeder Zustellung prüfen | eigener Wert, mindestens 16 Zeichen; nicht der API-Schlüssel „Theirstack“ |
| Kampagnen-Import-Webhook | Credential „StepSales Kampagnen-Import Secret“ (Header Auth) | n8n, angelegt am 2026-12-24 (#245), Header `X-StepSales-Secret` | Aufrufer des Workflows „Kampagnen-Import“: Denis und Adel (Entscheidung Denis, 2026-12-22, #245); nur sie bekommen den Wert | eigener Wert, nicht der des Tools-Webhooks: Die Agents sollen keine Kampagnen anlegen können |
| LiveKit (Agents) | `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_SIP_OUTBOUND_TRUNK_ID` | LiveKit Cloud (setzt die ersten drei selbst), lokal `.env` | Agent meldet sich an und wählt | LiveKit kennt laut Runbook keine eingeschränkten Schlüssel |
| LiveKit (n8n) | Credential „StepSales LiveKit“ (Quelltext und n8n, seit #335) | n8n | Token für `CreateDispatch` (5 Minuten, ein Raum) und Prüfung der Webhook-Signatur | API-Secret des Projekts |
| LiveKit (Dashboard) | `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | Cloudflare-Worker-Secret | Räume auflisten (Token 60 Sekunden, nur `roomList`) | eigener Schlüssel `stepsales-dashboard` |
| Stripe (n8n) | Credential „StepSales Stripe Test“ (Quelltext und n8n, seit #335); für live geplant „StepSales Stripe Live“ | n8n | Kunde, Rechnung, Positionen, Finalisieren, Versand, Event abfragen | aus dem Quelltext: Kunden schreiben, Rechnungen schreiben, Events lesen |
| Stripe (Dashboard) | `STRIPE_API_KEY` | Cloudflare-Worker-Secret | offene und bezahlte Rechnungen zählen | eingeschränkter Schlüssel, nur „Invoices: Read“ |
| Stripe-Webhook | Credential „StepSales Stripe Webhook Test“ (Typ Crypto, Feld „Hmac Secret“); für live geplant „StepSales Stripe Webhook Live“ | n8n, angelegt am 2026-12-22 (#232); den Wert erzeugt Stripe je Endpunkt (`whsec_…`) | Signatur jeder Zustellung prüfen | nur Prüfung, kein Zugriff auf Stripe; Test und Live haben verschiedene Werte; nicht der API-Schlüssel |
| Apify (n8n) | Credential „Apify account“ | n8n | Abruf der Lead-Quellen | nicht festgelegt |
| Telegram (Wächter, #696) | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Cloudflare-Worker-Secret (noch nicht gesetzt); derselbe Bot wie in n8n | Ausfälle melden | nur Nachrichten des Bots |
| Kampagnen-Import (Dashboard, #245) | `KAMPAGNEN_IMPORT_SECRET`, `KAMPAGNEN_IMPORT_PERSONEN` | Cloudflare-Worker-Secret (gesetzt am 2026-12-25) | Voice Control ruft „Kampagnen-Import“ auf; das zweite ordnet der Anmeldung den Namen im Protokoll zu | derselbe Wert wie die n8n-Credential „StepSales Kampagnen-Import Secret“; geht nie an den Browser |
| Apify (Dashboard) | `APIFY_TOKEN` | Cloudflare-Worker-Secret | Verbrauch gegen Limit | nicht festgelegt (Runbook: „Personal API token“) |
| TheirStack | Credential „Theirstack“ (Header `Authorization`) | n8n | Abruf über die Schnittstelle (ADR-0030) | nicht festgelegt |
| Telegram | Credential „StepSales Alerts (Telegram)“ | n8n | Alert, Tagesbericht, Aufgabe nach Zahlung | Bot-Token; Gruppe aus `Config.telegram_chat_id` |
| Gmail | Credential „StepSales Gmail“ | n8n | Mails an Kunden und Alarm-Mails | OAuth2; Konto aus `Config.absender_adresse` |
| Google Kalender | Credential „StepSales Google Calendar“ | n8n (am 2026-12-10 nicht vorhanden) | Termin für den Zweitanruf | OAuth2; Kalender aus `Config.kalender_id` |
| n8n-Schnittstelle | `N8N_API_KEY` | Cloudflare-Worker-Secret | Dashboard zeigt Workflows und Läufe | nur `workflow:list`, `execution:list`, falls n8n Scopes anbietet |
| OpenAI | `OPENAI_API_KEY` | LiveKit-Cloud-Secret beider Agents; Pflicht bei `STEPSALES_GPTLIVE_BACKEND=openai` (Standard seit #549) | GPT-Live direkt bei OpenAI (ADR-0013) | nicht festgelegt |
| Langfuse | `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | LiveKit-Cloud-Secrets der Agents | Traces mit Transkripten (ADR-0008) | Schlüsselpaar des Projekts |
| Cloudflare Access | `TEAM_DOMAIN`, `POLICY_AUD`, `ALLOWED_EMAILS` | Cloudflare-Worker-Secrets | Worker prüft das Access-Token selbst | keine Zugangsdaten, aber nicht öffentlich |
| GitHub Actions | `GITHUB_TOKEN` | von GitHub je Lauf | gitleaks; Labels, Kommentare und Start von `opencode.yml` für die Backlog-Stufen (`backlog-stufen.yml`, #711) und den Autofix-Scanner (`opencode-autofix.yml`) | gitleaks und `ci.yml` (PR-Text für die Doku-Prüfung, #793): `contents: read`, `pull-requests: read`; Backlog-Stufen: `issues: write`, `actions: write`; Autofix-Scanner: `contents/pull-requests/checks: read`, `actions: write`, kein Modell und kein Secret |
| Live-Status (GitHub Actions, #794) | `CF_ACCESS_CLIENT_ID`, `CF_ACCESS_CLIENT_SECRET` | GitHub-Actions-Secrets des Repos (gesetzt am 2026-12-25) | `live-status.yml` liest `/api/status` in Voice Control über Cloudflare Access Service Auth und aktualisiert das feste Issue „Live-Status“ des Actions-Bots (`issues: write`, nur Text, keine Kommentare) | Service-Token „StepSales Live-Status“; Cloudflare Access Policy **Service Auth**; der Worker nimmt nur dieses eine Token an (Client-ID im Worker-Secret `STATUS_CLIENT_ID`) und nur auf `/api/status`, sonst 403 `email_missing`; `GITHUB_TOKEN` nur `contents: read`, `issues: write`; keine Schreibzugriffe auf n8n, Airtable, LiveKit oder Stripe |
| Claude (GitHub Actions) | `ANTHROPIC_API_KEY` | GitHub-Actions-Secret des Repos (laut Denis gesetzt am 2026-12-22, nicht nachgelesen) | derzeit keiner: `/oc` ersetzt `@claude`, `claude-mentions.yml` ist seit #711 abgeschaltet und bleibt als Reserve. Eingeschaltet laufen die Tests im selben Job, in dem der Schlüssel liegt (deshalb keine weiteren Secrets im Repo) | eigener Schlüssel nur für diesen Workflow, mit Ausgabenlimit in der Claude Console |
| OpenCode (GitHub Actions) | `OPENROUTER_API_KEY` | GitHub-Actions-Secret `OPEN_ROUTER_API_KEY` des Repos | `opencode.yml`: setzt auf neue Issues des Owners ohne Label `Backlog N`, auf das Wegfallen dieses Labels (von Hand durch den Owner oder durch `backlog-stufen.yml` per `workflow_dispatch`; der Job `pruefen` lässt nur offene Issues des Owners durch) und `/oc`-Kommentare des Owners um (unter Issues und unter eigenen PRs aus demselben Repo), mit `opencode-ai` 1.19.6 (fester Stand) und OpenRouter; Standardmodell DeepSeek V4.1 Flash 1214 mit Reasoning `high`, `/oc opus`, `/ocb opus` und `/oce opus` nehmen Opus 5.6. `/oc` antwortet auf Deutsch, `/ocb` auf Bosnisch (latinica), `/oce` auf Englisch. Neue Owner-Issues und `/oc`/`/ocb`/`/oce` unter Issues öffnen automatisch einen PR; der Kommentar nennt das Ergebnis und den PR-Link. `/oc`/`/ocb`/`/oce` unter einem eigenen PR arbeitet auf dem PR-Branch: Bei Konflikten führt der Workflow `main` ohne Commit zusammen, OpenCode löst die Marker auf, der zweite Job committet und pusht auf den bestehenden PR-Branch und kommentiert unter dem PR; kein neuer PR, kein `Closes`. `/oc ask` (Deutsch), `/ocb ask` (Bosnisch), `/oce ask` (Englisch) und `/oc pitaj` (Bosnisch) sind read-only: Der Workflow stellt keine Konflikte bereit, erstellt keinen Patch und veröffentlicht nichts, sondern kommentiert nur die Erklärung. `/oc bestätige`, `/ocb potvrdi`, `/oce confirm` oder `bestätige Empfehlung` führt die zuletzt vom Bot empfohlene Lösung aus (normaler Schreibmodus); der Workflow nimmt dafür die letzten Bot-Antworten in den Auftrag auf. Fork-PRs und fremde PRs laufen nicht; die OpenCode-Konfiguration wird aus `main` geladen. Kein Auto-Merge eines PR. Der Job mit Modell und Schlüssel hat nur Leserechte; Branch, PR, Kommentar und Push schreibt ein zweiter Job ohne Modell und ohne Schlüssel. Fremde Kommentare und fremde Issues gehen nicht ins Modell. Der Scanner `opencode-autofix.yml` startet `opencode.yml` per `workflow_dispatch` höchstens zweimal je PR-Commit und sechsmal je PR mit 30 Minuten Cooldown, nur für offene eigene PRs aus demselben Repo und nur bei Merge-Konflikt oder fehlgeschlagenen Checks `Tests und ruff`, `Dashboard` oder `Code-Prüfung`; Graphify, Secret-Scan und Audit sind ausgenommen. Optionales Secret `OPENCODE_PUSH_TOKEN` (fine-grained PAT mit `contents: write`, `pull_requests: write`, `issues: write`) wird nur im schreibenden Veröffentlichungs-Job ohne Modellschlüssel verwendet, damit Pushes native `pull_request`-Events auslösen. Ohne dieses Secret nutzt der Job `GITHUB_TOKEN` und startet `ci.yml`, `security.yml` und `dashboard.yml` per `workflow_dispatch` auf dem gepushten Branch neu; der Veröffentlichungs-Job hat dafür `actions: write`. Restrisiko: Die Tests laufen im selben Job wie der Schlüssel, auch auf dem PR-Branch; deshalb nur eigene PRs des Owners im selben Repo | eigener Schlüssel nur für diesen Workflow, mit Ausgabenlimit bei OpenRouter |

### Webhooks und Formular

| Workflow | Pfad | Prüfung | Test in `agent/tests/` |
| --- | --- | --- | --- |
| Agent-Tools (`agent-tools.ts`) | `POST /webhook/stepsales-tools` | ja: Header-Auth von n8n mit „StepSales Tools Secret“, danach „Validate request“, sonst 400 | `test_n8n_webhook_auth.py::test_tool_webhooks_require_the_secret_header`, `::test_tool_webhooks_validate_before_any_airtable_node`, `test_n8n_workflows.py::test_validate_request_rejects_bad_contract` |
| Inbound (`inbound.ts`) | `POST /webhook/stepsales-inbound` | ja: dieselbe Header-Auth, danach „Validate inbound“, sonst 400 | dieselben zwei Tests in `test_n8n_webhook_auth.py`, `test_n8n_inbound.py::test_validate_rejects_bad_requests` |
| LiveKit-Ereignisse (`livekit-ereignisse.ts`) | `POST /webhook/stepsales-livekit` | ja: JWT von LiveKit (HS256, API-Secret) und SHA-256 des Rohtexts; ohne gültige Signatur passiert nichts, die Antwort ist trotzdem 200 | `test_n8n_webhook_auth.py::test_livekit_signature_node_verifies_with_the_livekit_secret`, `::test_livekit_failed_checks_lead_nowhere`, `::test_livekit_event_without_token_or_hash_is_dropped`, `test_n8n_livekit_ereignisse.py::test_signature_must_match_body_hash`; IDs aus dem Merkmal `dnc_pending` (#532) nur nach Musterprüfung: `test_dnc_pending.py::test_inbound_room_uses_the_marker_and_hides_the_room_name` |
| Zahlung (`zahlung.ts`; Signaturprüfung seit 2026-12-22 in n8n, Workflow seit 2026-12-23 veröffentlicht, #232) | `POST /webhook/stepsales-stripe` | ja, zweifach: (1) `Stripe-Signature`, HMAC-SHA256 über Zeitstempel und Rohtext mit „StepSales Stripe Webhook Test“, ein passendes `v1` genügt, Vergleich in fester Laufzeit, höchstens 5 Minuten Abstand; (2) Abfrage des Events bei Stripe über die ID aus dem signierten Text. Sonst 400; ohne gültige Signatur weder Anfrage an Stripe noch Airtable | `test_n8n_webhook_auth.py::test_stripe_valid_signature_passes`, `::test_stripe_one_matching_v1_is_enough_while_the_secret_is_rolled`, `::test_stripe_missing_or_malformed_signature_is_rejected`, `::test_stripe_wrong_signature_is_rejected`, `::test_stripe_signature_expires_after_five_minutes`, `::test_stripe_without_a_computed_hmac_nothing_passes`, `::test_stripe_webhook_rejects_before_any_request_or_booking`, `::test_stripe_event_is_still_fetched_from_stripe_as_second_check`, `test_n8n_zahlung.py::test_event_rejected` |
| Lead-Quellen (TheirStack) (`lead-quellen-theirstack.ts`, #217; in n8n seit 2026-12-15, **inaktiv**, seit 2026-12-17 mit „StepSales Scraping Secret“ am Webhook, mit und ohne Secret getestet: #465) | `POST /webhook/stepsales-scraping-start` | ja: Header-Auth mit „StepSales Scraping Secret“ (fehlt oder falsch → 403), danach „Anfrage prüfen“ (nur `regel_ids`, 1 bis 20), sonst 400; Start nur mit `Config.scraping_enabled = true` | `test_n8n_webhook_auth.py::test_scraping_start_requires_its_own_secret_header`, `::test_scraping_start_validates_before_any_airtable_or_theirstack_node`, `test_lead_quellen_theirstack.py::test_webhook_body_is_checked_before_anything_runs` |
| Nach Zahlung (`nach-zahlung.ts`) | Formular `/form/stepsales-angaben?token=…` | ja: Token aus der Mail (32 Hex-Zeichen aus dem Crypto-Node von n8n, #62), sonst Seite „Link ungültig“ | `test_n8n_webhook_auth.py::test_form_opens_only_with_the_exact_token`, `::test_form_never_falls_back_to_another_submission`, `test_n8n_nach_zahlung.py::test_form_rejects_bad_links` |
| Kampagnen-Import (`kampagnen-import.ts`, #245, aktiv seit 2026-12-25) | `POST /webhook/stepsales-kampagnen-import` | ja: Header-Auth von n8n mit dem eigenen Credential „StepSales Kampagnen-Import Secret“, danach „Anfrage prüfen“ (Anfrage und Datei gegen das Schema), sonst 400; bis dahin kein Airtable-Node | `test_n8n_webhook_auth.py::test_campaign_import_requires_its_own_secret_header`, `::test_campaign_import_validates_before_any_airtable_node`, `test_n8n_kampagnen_import.py::test_nothing_touches_airtable_before_the_request_is_valid` |
| TheirStack-Eingang (`theirstack-eingang.ts`, #258, seit 2026-12-22 in n8n veröffentlicht) | `POST /webhook/stepsales-theirstack-2fbee4dad6b4` | ja: kein Header-Auth möglich (TheirStack sendet keinen eigenen Header); HMAC-SHA256 über den Rohtext mit dem eigenen Credential „StepSales TheirStack Webhook Secret“, Vergleich mit `X-TheirStack-Signature-256` in fester Laufzeit, sonst 403; bis dahin weder Puffer noch Airtable. Falsche Aufrufe schreiben höchstens eine Fehler-Log-Zeile je Stunde | `test_n8n_webhook_auth.py::test_theirstack_doc_example_gives_the_documented_signature`, `::test_theirstack_correct_signature_with_the_doc_values_passes`, `::test_theirstack_genuine_delivery_passes_although_crypto_drops_the_binary`, `::test_theirstack_wrong_signature_is_rejected`, `::test_theirstack_signature_is_over_the_raw_text_not_the_parsed_json`, `::test_theirstack_rejects_with_403_before_anything_is_stored`, `test_theirstack_webhook.py::test_receiver_answers_200_right_after_storing_and_once_per_event_id` |
| Transkript ablegen (`transkript-ablegen.ts`, #483, **nur Quelltext, nicht in n8n**) | `POST /webhook/stepsales-transkript` | ja: Header-Auth von n8n mit „StepSales Tools Secret“, danach „Validate transcript“ (Umschlag, Call-ID, Einträge), sonst 400; bis dahin weder Airtable noch R2. Abgelegt wird nur, wenn `Anrufe.Testdaten` gesetzt ist | `test_n8n_webhook_auth.py::test_every_public_entry_is_listed`, `::test_validation_node_list_covers_both_tool_webhooks`, `test_n8n_transkript_ablegen.py::test_invalid_requests_are_rejected`, `::test_only_test_calls_are_stored_whatever_the_agent_says` |

**Grenze bei Stripe (#232):** Das Secret liest nur der Crypto-Node aus dem Credential; es steht weder im Quelltext noch in den Ausführungsdaten. In den Ausführungsdaten stehen aber der Rohtext des Events, der Header und die berechnete Signatur dieses einen Aufrufs. Wer Läufe in n8n lesen darf, sieht sie; für einen anderen Text oder Zeitstempel taugt die Signatur nicht. Die von Stripe zusätzlich empfohlene Beschränkung auf Stripe-Adressen ist nicht eingerichtet.

Die Tests lesen den Quelltext. Ob n8n einen Aufruf ohne Secret wirklich ablehnt, zeigt nur ein Aufruf gegen den Webhook; der gehört zur Aktivierung (für „Inbound“ am 2026-12-04 gemacht, siehe `docs/runbooks/inbound.md`).

**Neuer Webhook oder neues Formular:** `test_n8n_webhook_auth.py::test_every_public_entry_is_listed` schlägt fehl, bis der Eingang dort eingetragen ist. Zuerst festlegen, wie er die Echtheit prüft, dann eintragen, einen Test ergänzen und die Tabelle oben nachziehen.

Seit dem 2026-12-14 (#232, drei Hinweise von Graphify zu PR #295) sucht derselbe Test Eingänge auch in JSON-Dateien unter `n8n/workflows/` (ein abgelegter n8n-Export fiele sonst durch). Eine Vorlage unter `templates/` gilt nur als gedeckt, wenn sie denselben Eingang trägt wie die gelistete Datei in `src/` und der Generator aus ihr genau diese Datei erzeugt. Die Nodes, die bei Agent-Tools und Inbound vor dem ersten Airtable-Zugriff prüfen, stehen als feste Liste im Test (`VALIDATION_NODES`): Wer einen davon umbenennt, zieht die Liste nach.

### Wiederholen

Vor dem ersten echten Anruf und nach jeder Änderung an Zugängen: Regelsatz (`gh api repos/dsactivi-2/StepSales_v2/rulesets`), Liste der n8n-Credentials und der aktiven Workflows, Bindings des Workers, Access-Regel, Konto-Mitglieder bei Cloudflare, dazu die Punkte aus „Was nicht geprüft wurde“.

## Personendaten

Transkripte und Leads liegen in Langfuse und Airtable, nie im Repo. Aufzeichnung echter Gespräche bei LiveKit (Ton, Transkript, Traces, Logs) ist im Code ausdrücklich an (`STEPSALES_RECORD`, [ADR-0037](docs/adr/0037-aufzeichnung-von-gespraechen.md)). Löschfrist laut Entscheidung 15 Tage (#504); bei LiveKit gilt nach Doku fest 30 Tage, bei Langfuse nur mit Plan Pro oder höher einstellbar (#505).

## Meldung

Sicherheitsprobleme direkt an den Owner (@dsactivi-2), nicht öffentlich als Issue mit Details.

## Cognee-GitHub-Quelle (#310)

Stand 2026-12-11: In diesem Arbeitsschritt wurde keine Cognee-GitHub-App installiert und keine Verbindung hergestellt. Die Cognee-UI zeigt nach Anmeldung eine bestehende GitHub-Verbindung zu `dsactivi-2` mit einem Repository; Adel kann sie als Member nicht verwalten. Zielrepo, App-Identität und Rechte sind nicht verifiziert (`GET /user/installations`: 403). App-Name/Slug und Rechte bleiben bis zur Einsicht in den konkreten Grant offen. Nur `dsactivi-2/StepSales_v2` auf GitHub- und Cognee-Seite; keine Schreibrechte ohne neue Owner-Entscheidung, kein Grant ohne konkretes „bestätige“. Cognee kann das ganze ausgewählte Repo lesen. Disconnect behält GitHub-Inhalte und App; Dataset-Löschung und Deinstallation brauchen eigene Freigaben. Ablauf, Nachweise und offene Punkte: [Cognee-Prüfung](docs/cognee/README.md), [ADR-0032](docs/adr/0032-cognee-github-wissensindex.md).
