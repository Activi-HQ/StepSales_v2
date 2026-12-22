# Mail-Vorlagen (Airtable `Mail-Vorlagen`, `tblLxwddcbRNedW31`)

Versionierte Fassung der Texte. Wahrheit ist Airtable; nach jeder Änderung dort diese Datei nachziehen.

Stand: 2026-12-02 (#66, [ADR-0017](../docs/adr/0017-marke-stepsales-vertragspartner-step2job.md)): jede Vorlage nennt im Gruß „StepSales, eine Marke der Step2Job GmbH“; Angebot und Zahlungslink nennen die Step2Job GmbH als Vertragspartner bzw. Rechnungssteller.

Stand: 2026-12-05 (#138, Entscheidung des Owners): `payment_link_v1` heißt im Betreff „Ihre Rechnung für …“, verweist auf Rechnung, PDF und Zahlungsziel und nennt die Zahlungsarten Karte und Überweisung. SEPA-Lastschrift wird nicht angeboten. In Airtable geändert und zurückgelesen am 2026-12-05.

Stand: 2026-12-08 (#66, [ADR-0024](../docs/adr/0024-rechnungsversand-durch-stripe.md)): `offer_v1` und `fu2_v1` sprechen von der Rechnung statt vom Zahlungslink, weil Stripe die Rechnung mit PDF und Bezahllink verschickt.

Stand: 2026-12-10 (#231): „Mail senden“ kann im Quelltext eine Vorlage je Kampagne wählen und kennt drei Platzhalter für die Aktion. Noch nicht in n8n übernommen; das Feld `Mail-Vorlagen.Kampagne` ist in Airtable noch nicht angelegt. Kein Text unten wurde geändert, und keine Vorlage nutzt die neuen Platzhalter. Die Texte schreibt Denis.

Stand: 2026-12-22 (#627, Entscheidung Denis, 17:06 Uhr): `material_v1` nennt die empfohlenen Kanäle mit Leistung und Laufzeit, ohne Preis, statt der Pakete. Den ganzen Text hat Denis freigegeben (Chat, 2026-12-22, 17:53 Uhr). In Airtable geändert am 2026-12-22 gegen 18:39 Uhr (Freigabe Denis, Chat, 18:23 Uhr).

Platzhalter `{{…}}` füllt „StepSales – Mail senden“. Fehlt ein Wert (auch `{{signatur}}` aus `Config.mail_signatur`), wird nicht gesendet. Einzige Ausnahme (#627): Ist kein Rückruf vereinbart, entfällt im Text die ganze Zeile mit `{{rueckruf}}` samt Leerzeile davor. Der Satz muss darum in einer eigenen Zeile stehen.

## Vorlage je Kampagne und Platzhalter der Aktion (#231)

**Welche Vorlage genommen wird** (je Zweck, nur aktive Vorlagen):

1. die Vorlage, in deren Feld `Kampagne` die Kampagne des Leads steht (`Leads.Kampagne`);
2. sonst die allgemeine Vorlage: Feld `Kampagne` leer;
3. sonst keine: Versand blockiert mit `template_missing`.

Eine Vorlage, die nur für eine andere Kampagne gilt, wird nie genommen. Ein Lead ohne Kampagne bekommt die allgemeine Vorlage. Je Zweck und Kampagne soll genau eine Vorlage aktiv sein; bei mehreren nimmt der Workflow die erste, die Airtable liefert (so war es schon bisher bei zwei aktiven Vorlagen eines Zwecks). Solange das Feld `Kampagne` fehlt, sind alle Vorlagen allgemein, und es ändert sich nichts.

**Platzhalter der Aktion.** Sie kommen nur aus dem Angebot, zu dem die Mail gehört (`Angebote.Aktion`, gesetzt von `create_offer`, #213). Der Aufrufer kann sie nicht setzen.

| Platzhalter | Wert | Quelle | Beispiel (fiktiv) |
| --- | --- | --- | --- |
| `{{aktion_name}}` | Name der Aktion, höchstens 80 Zeichen; ein längerer Name wird nach 80 ganzen Zeichen gekürzt, ohne Marker am Ende | `Aktionen.Aktion` | TEST Winteraktion |
| `{{aktion_prozent}}` | Rabatt dieses Angebots, mit Prozentzeichen | `Angebote.Rabatt` | 8 % |
| `{{aktion_gueltig_bis}}` | letzter Tag der Aktion | `Aktionen.Gültig bis` | 12.12.2026 |

- `{{aktion_prozent}}` ist der Rabatt, der im Angebot steht (dieselbe Zahl wie in `{{rabatt}}`). Bei einer Aktion der Art `verhandlungsrabatt_bis` ist das der vereinbarte Rabatt, nicht die Obergrenze der Aktion. So widerspricht die Mail nie dem Preis. Ob stattdessen die Obergrenze stehen soll, entscheidet Denis (Frage im PR zu #231).
- Die Werte gibt es nur für Mails mit Angebot: `offer`, `fu1`, `fu2`, `fu3`. `recap`, `material` und alle anderen Mails haben kein Angebot und damit keine Aktion.
- Alle drei bleiben leer, sobald die Aktion nicht mehr läuft: `Aktiv` aus, `Gültig bis` vorbei (der letzte Tag zählt ganz, `Config.timezone`) oder `Gültig bis` kein Datum. Ein leeres `Gültig bis` heißt Aktion ohne Ende. Das ist dieselbe Regel wie bei den Follow-ups und gilt für jede Mail, auch für eine, die die Agentin im Gespräch auslöst.
- Fehlt ein Wert, wird die Mail nicht gesendet (`placeholder_missing`, wie bei jedem Platzhalter, ADR-0010). Das gilt für ein Angebot ohne Aktion, für eine Aktion ohne `Gültig bis` oder mit einem Wert, der kein Datum ist (nur `{{aktion_gueltig_bis}}`), und für jede Mail ohne Angebot. Eine Vorlage mit diesen Platzhaltern passt also nur zu Angeboten mit Aktion. Der blockierte Versand steht in `Follow-ups` mit Status `failed`.
- Bereits vorhanden und immer gefüllt (nur Angebotsmail): `{{rabatt}}`, zum Beispiel „8 % (Aktion TEST Winteraktion: Entscheidung heute)“ oder „kein Rabatt“ (#213).

## `material_v1` (material)

**Betreff:** Infos zu Multiposting für {{firma}}

```text
Guten Tag {{ansprechpartner}},

wie versprochen die Informationen zu den empfohlenen Kanälen:
{{kanaluebersicht}}

Wir hatten für den Rückruf vereinbart: {{rueckruf}}.

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

`{{kanaluebersicht}}`: eine Zeile je Kanal, zum Beispiel „- TEST-Portal, 30 Tage: Leistung A; Leistung B“ (fiktiv). Quelle: `Kanäle.Kanal`, `Laufzeit Tage`, `Leistungen`; nie ein Preis.

## `fu1_v1` (fu1)

**Betreff:** Kurze Nachfrage zu Ihrem Angebot

```text
Guten Tag {{ansprechpartner}},

hatten Sie schon Gelegenheit, sich das Angebot für {{paket}} anzusehen? Eine kurze Antwort genügt – "passt" oder "lieber kurz telefonieren".

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `payment_link_v1` (payment_link)

**Betreff:** Ihre Rechnung für {{paket}}

```text
Guten Tag {{ansprechpartner}},

vielen Dank für Ihren Auftrag. Hier ist Ihre Rechnung über {{endpreis}} netto zzgl. USt. für {{paket}}:
{{link}}

Über den Link können Sie die Rechnung ansehen, als PDF herunterladen und direkt bezahlen, per Karte oder Überweisung. Das Zahlungsziel steht auf der Rechnung.

Rechnungssteller ist die Step2Job GmbH, Berlin.

Kurz nach Zahlungseingang erhalten Sie von uns die Abfrage für Ihre Anzeigendaten.

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `post_sale_request_v1` (post_sale_request)

**Betreff:** Damit Ihre Anzeige live geht: bitte diese Angaben

```text
Guten Tag {{ansprechpartner}},

vielen Dank für Ihre Zahlung. Damit wir Ihre Anzeige veröffentlichen können, brauchen wir noch ein paar Angaben. Bitte füllen Sie dieses kurze Formular aus (ca. 5 Minuten):

{{link}}

Sobald die Anzeige online ist, geben wir Ihnen Bescheid.

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `published_confirmation_v1` (published_confirmation)

Neu 2026-12-03 (#62). Geht raus, wenn das Team die Einreichung auf „veröffentlicht“ setzt.

**Betreff:** Ihre Anzeige ist online

```text
Guten Tag {{ansprechpartner}},

Ihre Anzeige für {{firma}} ist jetzt veröffentlicht. Vielen Dank für Ihr Vertrauen!

Wenn Sie etwas ändern möchten, antworten Sie einfach auf diese Mail.

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `payment_confirmation_v1` (payment_confirmation)

**Betreff:** Zahlung erhalten – vielen Dank

```text
Guten Tag {{ansprechpartner}},

wir haben Ihre Zahlung über {{betrag}} für {{paket}} erhalten. Vielen Dank!

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `appointment_confirmation_v1` (appointment_confirmation)

**Betreff:** Bestätigung: unser Gespräch am {{termin}}

```text
Guten Tag {{ansprechpartner}},

hiermit bestätige ich unser Gespräch am {{termin}}. Ich rufe Sie unter {{telefon}} an.

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `recap_v1` (recap)

**Betreff:** Zusammenfassung unseres Gesprächs

```text
Guten Tag {{ansprechpartner}},

danke für Ihre Zeit. Kurz zusammengefasst:
{{zusammenfassung}}

Nächster Schritt: {{naechster_schritt}}

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `offer_v1` (offer)

**Betreff:** Ihr Angebot: {{paket}} für {{firma}}

```text
Guten Tag {{ansprechpartner}},

vielen Dank für das angenehme Gespräch. Wie besprochen erhalten Sie unser Angebot:

Paket: {{paket}}
Leistungen: {{leistungen}}
Preis: {{endpreis}} netto
Gültig bis: {{gueltig_bis}}

Vertragspartner und Rechnungssteller ist die Step2Job GmbH, Berlin.

Wenn alles passt, antworten Sie einfach kurz auf diese Mail – dann erhalten Sie die Rechnung per Mail, mit PDF und Link zum Bezahlen.

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

**Vorschlag #213 (noch nicht in Airtable, braucht „bestätige“):** In `offer_v1` nach „Preis:“ die Zeile `Rabatt: {{rabatt}}` ergänzen. n8n füllt `{{rabatt}}` immer, zum Beispiel „8 % (Aktion Winteraktion: Entscheidung heute)“ oder „kein Rabatt“; die Mail wird also nicht blockiert.

## `fu3_v1` (fu3)

**Betreff:** Letzte Nachfrage

```text
Guten Tag {{ansprechpartner}},

ich möchte Sie nicht weiter stören. Falls das Thema für Sie noch aktuell ist, antworten Sie gern kurz – sonst schließe ich den Vorgang.

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## `fu2_v1` (fu2)

**Betreff:** Erinnerung: Ihr Angebot für {{paket}}

```text
Guten Tag {{ansprechpartner}},

ich wollte kurz an unser Angebot erinnern. Es ist noch bis {{gueltig_bis}} gültig. Soll ich Ihnen direkt die Rechnung schicken?

Freundliche Grüße
{{absender_name}}
StepSales, eine Marke der Step2Job GmbH

{{signatur}}
```

## Signatur (`Config.mail_signatur`) – Entwurf, noch nicht in Airtable

Bleibt leer, bis die Pflichtangaben der GmbH vorliegen (#70). Solange ist jeder Mailversand blockiert (fail-closed, `airtable/schema.md` Regel 9). Werte in `<…>` liefert der Owner.

```text
--
StepSales – eine Marke der Step2Job GmbH
Step2Job GmbH · <Straße Hausnr.> · <PLZ> Berlin · step2job.com
Geschäftsführung: <Name>
Sitz Berlin · Registergericht: <Amtsgericht> · <HRB-Nr.>
USt-IdNr.: <DE…>
```
