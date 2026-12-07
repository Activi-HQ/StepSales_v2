# ADR-0024: Rechnungsversand durch Stripe

- **Status:** Akzeptiert für die Entscheidung des Owners (Denis, Chat 2026-12-05, 20:22 CET: „Ich bestätige all deine Empfehlungen“, #141). Absenderadresse (unten, Punkt 5) vorgeschlagen; Freigabe mit dem Merge dieses ADR.
- **Datum:** 2026-12-07
- **Ersetzt:** in [ADR-0018](0018-rechnung-zahlung-und-onboarding.md), Ergänzung 2026-12-05, Punkt 2 den Satz „Stripe verschickt die Rechnung nicht selbst (`auto_advance=false`, kein Aufruf von `/send`); den Link verschickt unser Workflow.“ Der Rest von ADR-0018 gilt weiter.

## Kontext

Bisher war geplant: n8n legt die Stripe-Rechnung an (`collection_method=send_invoice`, `auto_advance=false`), und eine eigene Mail über Gmail (Vorlage `payment_link_v1`) schickt dem Kunden den Link zur Bezahlseite.

Stand am 2026-12-05 (live gelesen, Einzelheiten in #141):

- `zahlung.ts` legt die Rechnung an und ruft keinen Versand auf. `agent-tools.ts` antwortet auf `send_payment_link` immer `payment_not_enabled`. Kein Workflow verschickt eine Mail mit Zweck `payment_link`.
- `nach-zahlung.ts` liest die Empfängeradresse für die Formular-Mail aus `Follow-ups` (`{Stufe}='payment_link'`, `{Status}='sent'`).
- Die Sperren `lead_dnc` und `test_mode` gibt es nur in `mail-senden.ts`, nicht in `zahlung.ts`.
- Der Stripe-Kunde wird ohne Anschrift angelegt.

Eine eigene Mail heißt: eine zweite Stelle für Wortlaut, Zustellung und Fehler. Stripe kann die Rechnung mit PDF und Bezahllink selbst verschicken und später auch erinnern.

## Entscheidung

1. **Stripe verschickt die Rechnung.** Nach dem Finalisieren ruft n8n den Versand bei Stripe auf (`POST /v1/invoices/{id}/send`). Die Mail kommt von Stripe, mit PDF und Link zur Bezahlseite.
2. **n8n bleibt zuständig für alles andere:** Rechnung anlegen, Zahlung zuordnen, Abgleich. Den Status `paid` setzt weiter nur der Webhook ([ADR-0006](0006-zahlungsstatus-nur-per-stripe-webhook.md)).
3. **Sperren vor dem Versand** (in `zahlung.ts`, wie in `mail-senden.ts`): Lead mit `DNC` → Abbruch `lead_dnc`; `Config.test_mode=true` und Lead nicht `Testdaten` → Abbruch `test_mode`. Abgebrochen wird vor dem Anlegen der Rechnung, damit keine offene Rechnung ohne Versand entsteht.
4. **Nachweis in Airtable:** Nach erfolgreichem Versand legt n8n einen Eintrag in `Follow-ups` an (`Stufe=payment_link`, `Status=sent`, Empfänger = Rechnungsadresse). „Nach Zahlung“ liest die Adresse von dort, ohne Änderung. Keine Schemaänderung nötig.
5. **Absender (vorgeschlagen, Option A):** Standardabsender von Stripe (Adresse von stripe.com, Anzeigename „Step2Job GmbH“); Antworten gehen an `info@stepsales.net` (Support-Kontakt in Stripe, ADR-0018). Eine eigene Absenderdomain `stepsales.net` (Option B) folgt als eigenes Ticket nach dem ersten Live-Lauf.
6. **Vorlage `payment_link_v1`** wird nicht mehr verschickt. Sie bleibt in Airtable, bis #66 und #122 über Deaktivierung und Wortlaut entscheiden.
7. **Zahlungserinnerung** später über Stripe (Einstellung im Stripe-Konto), nicht über eigene Mails; Einzelheiten in #73.

Mitentschieden am 2026-12-05 (#141): A4-Übernahme nach n8n zusammen mit dem Versand (#145); Agent-Prompt als eigener Pull Request (#146); erst Versand, dann #136. Eine E-Rechnung ist 2027 nicht nötig (Umsatz 2026 laut Denis unter 800.000 €).

## Konsequenzen

- Eine Stelle für die Kundenmail weniger. Text und Gestaltung der Rechnungsmail kommen aus dem Stripe-Konto (Branding, Sprache des Kunden). Den deutschen Betreff und Text der Stripe-Mail hat noch niemand gelesen.
- `send_payment_link` erzeugt eine Stripe-Rechnung und lässt sie von Stripe verschicken. „Stripe Checkout“ ist damit in allen Verträgen ersetzt.
- `Config.stripe_tax_rate_id` gehört zum Stripe-Modus: Ein Steuersatz aus dem Testmodus gilt nicht im Live-Modus. Beim Umschalten auf live (#122) muss der Wert mitwechseln. Heute steht dort ein Testwert.
- Folgearbeiten: Bau inaktiv per Pull Request (#144), Übernahme nach n8n mit A4 und neue Testrechnung (#145), Agent-Prompt (#146), Wortlaut der Vorlagen (#66).

## Offen

- **Test der Mail:** Laut API-Referenz verschickt Stripe im Testmodus keine Rechnungsmail; eine andere Seite der Doku nennt Adressen des eigenen Teams als Ausnahme. Entscheiden in #145: Testmodus mit Team-Adresse probieren oder eine echte Rechnung im Live-Modus an die eigene Adresse (danach stornieren).
- **Rechnungsanschrift des Kunden:** entschieden in #143, festgehalten in [ADR-0025](0025-rechnungsanschrift-im-gespraech.md) (Nachtrag 2026-12-07). Gebaut in #144, noch nicht in n8n übernommen.

## Verworfene Alternativen

- **Eigene Mail über Gmail mit Link** (bisheriger Plan, Vorlage `payment_link_v1`): zweite Stelle für Wortlaut und Zustellung, Rechnungs-PDF nicht im Anhang, Erinnerungen müssten selbst gebaut werden.
- **Absenderdomain `stepsales.net` sofort einrichten** (Option B): braucht DNS-Einträge (TXT, CNAME, DKIM) und eine passende DMARC-Regel, die Prüfung dauert bis zu 72 Stunden. Die Domain verschickt schon über Google, ein Fehler träfe die Zustellung aller Mails der Domain. Deshalb erst nach dem ersten Live-Lauf.
