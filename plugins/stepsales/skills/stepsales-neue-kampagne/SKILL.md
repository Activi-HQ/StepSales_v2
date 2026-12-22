---
name: stepsales-neue-kampagne
description: Fragt alles ab, was für eine neue StepSales-Kampagne nötig ist, und erzeugt daraus die Aufnahme-Datei (JSON) für den Import. Verwenden, wenn jemand eine neue Kampagne, ein neues Verkaufsprojekt, einen neuen Leitfaden oder eine neue Rabatt-Aktion für StepSales anlegen oder vorbereiten will.
---

# Neue StepSales-Kampagne aufnehmen

StepSales ist das ganze System. Eine Kampagne ist darin ein Verkaufsprojekt mit eigenen Lead-Regeln, eigenem Leitfaden und eigenen Aktionen. Die Agents bleiben dieselben (ADR-0028).

Dieser Skill erzeugt nur die Aufnahme-Datei. Er legt nichts in Airtable an, startet kein Scraping und keinen Anruf.

## Quellen

- Checkliste mit allen Fragen: `docs/kampagnen/AUFNAHME.md`
- Vorlage: `docs/kampagnen/kampagne.vorlage.json`
- Schema: `docs/kampagnen/kampagne.schema.json`

Liegen die Dateien nicht vor (Skill außerhalb des Repos), gilt der Aufbau unter „Aufbau der Datei“.

## Ablauf

1. Frag zuerst nach Name und Ziel der Kampagne und was verkauft wird.
2. Geh die Gruppen der Reihe nach durch, eine Gruppe je Nachricht: Grunddaten, Auftritt, Produkt und Abschluss, Zielgruppe und Lead-Regeln, Leitfaden, Rückruf, Aktionen, Anrufregeln, Mails, Test und Freigabe, Erfolg.
3. Nenn bei jeder Gruppe, was heute für alle Kampagnen gleich ist, und frag nur, ob es abweichen soll.
4. Fass nach jeder Gruppe in zwei Zeilen zusammen, was du verstanden hast.
5. Erzeuge am Ende die JSON-Datei und eine Liste der offenen Punkte.
6. Prüfe die Datei gegen das Schema. Im Repo: `cd agent && uv run pytest tests/test_kampagne_vorlage.py` prüft die Vorlage; für eine neue Datei dieselben Regeln von Hand anwenden und jeden Verstoß nennen.
7. Sag, wie es weitergeht: Der Import (Issue #245) legt die Kampagne als Entwurf an. Solange es ihn nicht gibt, ist die Datei die Vorlage für das Anlegen von Hand.

## Regeln

- **Nichts erfinden.** Preise, Rabatte, Rufnummern, Rechtsgrundlagen, Firmennamen und Laufzeiten kommen nur von der Person. Fehlt etwas: Feld auf `null`, Eintrag unter `offene_punkte`.
- **Keine Secrets, keine Bankdaten, keine echten Leads** in der Datei.
- `kampagne.status` ist immer `Entwurf`, `lead_regel.scraping.aktiv` immer `false`.
- Mindestens ein Leitfaden. Den Wortlaut gibt Denis frei; ein Leitfaden ist eine Prompt-Änderung und folgt `docs/testing/CHANGE-RULES.md`.
- Pflichtregeln gehören nicht in den Leitfaden, sie gelten immer: KI-Offenlegung im ersten Satz, E-Mail vor dem Versand bestätigen, „nicht mehr anrufen“ sofort umsetzen, keine erfundenen Fakten.
- Harte Ausschlüsse und die Sperrliste lassen sich je Kampagne nicht abwählen.
- Zur Rechtsgrundlage berätst du nicht. Notier die Antwort der Person oder trag den Punkt als offen ein.
- Datum als `JJJJ-MM-TT`. Rufnummer als `+49…` ohne Leerzeichen.

## Aufbau der Datei

```json
{
  "format_version": "0.1",
  "kampagne": { "id": "", "name": "", "ziel": "", "verantwortlich": "", "status": "Entwurf", "start": "", "ende": null, "prioritaet": 1, "sprache": "de" },
  "auftritt": { "anrufer_name": "", "vertragspartner": "", "rechnungssteller": "", "persona_name": null, "anzeigenummer": null, "absender_adresse": null, "reply_to": null },
  "produkt": { "beschreibung": "", "quelle": "kanal_katalog", "positionen": [], "nicht_versprechen": [], "abschlussweg": ["angebot_per_mail"], "nach_dem_kauf": null },
  "lead_regel": {
    "quellen": [], "suchbegriffe": [], "region": "bundesweit",
    "anzeige_alter_tage": { "von": 0, "bis": 30 }, "anrufbar_tage_nach_abruf": null, "firmengroesse": { "von": 10, "bis": 249 },
    "max_anzeigen_je_firma": 9, "zusaetzliche_ausschluesse": [], "rechtsgrundlage": null,
    "scraping": { "aktiv": false, "limit_anzeigen_je_lauf": null, "kostendeckel_usd_je_lauf": null, "kostendeckel_usd_je_monat": null, "zeitplan": "manuell" }
  },
  "leitfaeden": [ { "name": "", "portal": null, "ziel": "", "einstieg": "", "fragen": [], "positionierung": "", "einwaende": [ { "einwand": "", "antwort": "" } ], "verboten": [], "rabatt_modus": "nie_als_einstieg" } ],
  "inbound": { "bezug": null, "hinweise": [] },
  "aktionen": [ { "name": "", "info_fuer_agentin": "", "prozent": null, "art": "verhandlungsrabatt_bis", "gueltig_von": "", "gueltig_bis": "", "gilt_fuer": { "ebene": "kampagne", "wert": null } } ],
  "anrufregeln": { "anteil_leitungen_prozent": null, "tageslimit_anrufe": null, "abweichende_anrufzeiten": null },
  "mails": { "eigene_vorlagen": false, "follow_up_abstand_tage": null },
  "tests": { "szenario_outbound": "", "szenario_inbound": "", "freigabe_durch": "" },
  "erfolg": { "kennzahlen": [], "ziel": null, "budget_eur_je_monat": null },
  "offene_punkte": []
}
```

Pflichtformate (aus `kampagne.schema.json`; gelten auch, wenn das Schema nicht vorliegt):

- `kampagne.id`: nur Großbuchstaben, Ziffern und Unterstrich, 3 bis 40 Zeichen, Muster `^[A-Z0-9_]{3,40}$` (z. B. `K3_FRUEHJAHR`).
- `kampagne.prioritaet`: ganze Zahl 1 bis 99. `lead_regel.anrufbar_tage_nach_abruf`: `null` oder 1 bis 90. Prozentwerte 0 bis 100.
- `auftritt.anzeigenummer`: `null` oder Muster `^\+[1-9][0-9]{6,14}$`. Datum: Muster `^[0-9]{4}-[0-9]{2}-[0-9]{2}$`.
- Mindestens ein Eintrag in `lead_regel.quellen`, `produkt.abschlussweg` und `leitfaeden`.
- Nicht leer: `kampagne.name`, `kampagne.ziel`, `auftritt.anrufer_name`, `vertragspartner`, `rechnungssteller`, `produkt.beschreibung`, im Leitfaden `ziel`, `einstieg`, `positionierung`, `tests.szenario_outbound` und `szenario_inbound` (je mindestens 3 Zeichen); `kampagne.verantwortlich`, Leitfaden-`name`, Aktions-`name`, Positions-`name` und `tests.freigabe_durch` mindestens 2 Zeichen.

Längen und Anzahl (dieselben Grenzen wenden „Dispatcher“, „Inbound“ und Agent an; Längeres lehnt der Import ab, nichts wird gekürzt):

- `produkt.beschreibung`: höchstens 600 Zeichen.
- `leitfaeden[].einstieg` und `leitfaeden[].positionierung`: höchstens 600 Zeichen. `leitfaeden[].ziel` und `kampagne.ziel`: höchstens 400 Zeichen.
- `leitfaeden[].fragen`, `leitfaeden[].verboten` und `inbound.hinweise`: höchstens 8 Einträge zu je 300 Zeichen.
- `leitfaeden[].einwaende`: höchstens 8 Einträge; Einwand und Antwort zusammen höchstens 296 Zeichen (die Zeile `Einwand => Antwort` hat höchstens 300).
- `inbound.bezug`: höchstens 600 Zeichen.
- `aktionen[].info_fuer_agentin`: höchstens 600 Zeichen.
- Ist ein Text zu lang: der Person sagen, wo und um wie viel, und sie kürzen lassen. Nicht selbst kürzen.

Erlaubte Werte: `quelle` = `kanal_katalog` oder `eigene_liste`; `abschlussweg` = `angebot_per_mail`, `rechnung_per_stripe`, `zweittermin`; `zeitplan` = `manuell`, `taeglich`, `woechentlich`; `rabatt_modus` = `nie_als_einstieg` oder `aktion_darf_genannt_werden`; `art` = `verhandlungsrabatt_bis` oder `fester_aktionsrabatt`; `gilt_fuer.ebene` = `kampagne`, `portal`, `kanal_art`, `kanal`, `angebot`.

## Was heute für alle Kampagnen gleich ist (Stand 2026-12-09)

- Auftritt: „StepSales, eine Marke der Step2Job GmbH“; Rechnungssteller Step2Job GmbH; eine Rufnummer; eine Absender-Adresse.
- Lead-Regeln: Anzeige höchstens 30 Tage alt, Firma 10 bis 249 Mitarbeitende, höchstens 9 Anzeigen je Firma; Quellen stellenanzeigen.de und StepStone.
- Rabatt: höchstens 10 %, Angebot 7 Tage gültig.
- Anrufzeiten: Montag bis Freitag, 09:00 bis 17:00 Uhr.

Diese Werte je Kampagne zu ändern, ist geplant (Epic #207). Trag abweichende Wünsche trotzdem ein und vermerke unter `offene_punkte`, dass sie erst nach dem jeweiligen Ticket wirken.
