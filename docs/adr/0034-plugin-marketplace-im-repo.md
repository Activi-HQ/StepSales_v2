# ADR-0034: Plugin „stepsales“ über einen Marketplace im Repo verteilen

- **Status:** Akzeptiert (Denis, Sprachchat, 2026-12-14, 21:55 Uhr, #413)
- **Datum:** 2026-12-14

## Kontext

Das Plugin `stepsales` (#240) wurde als Datei `stepsales.plugin` gebaut und in der Claude-App hochgeladen. Für selbst hochgeladene Plugins beschreibt die Anthropic-Doku keinen Weg, eine neue Version einzuspielen. Plugins aus einem Marketplace oder dem Verzeichnis aktualisieren sich dagegen selbst aus ihrer Quelle; bei einem selbst hinzugefügten Marketplace von github.com lässt sich „Sync automatically“ einschalten ([Plugins](https://claude.com/docs/plugins/overview), abgerufen 2026-12-14). Claude Code holt eine neue Version nur, wenn sich die `version` des Plugins ändert ([Host and maintain a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace), Abschnitt „Release a new version“).

Zur Wahl standen drei Wege: weiter Datei hochladen, ein Marketplace in diesem Repo oder ein eigenes Repo für alle Plugins.

## Entscheidung

1. Dieses Repo ist ein Marketplace: `.claude-plugin/marketplace.json` im Wurzelordner (Name `stepsales-v2`) mit genau einem Eintrag `stepsales` → `./plugins/stepsales`.
2. Die Skills haben weiter genau eine Quelle: `.claude/skills/`. `plugins/stepsales/` ist eine erzeugte Kopie: `python .claude/plugin-src/build_plugin.py --repo`.
3. Die Version steht nur in `.claude/plugin-src/plugin.json`, nicht im Marketplace-Eintrag. Ändern sich die Skills, steigt die Version. `.claude/plugin-src/stand.json` hält fest, welcher Inhalt zu welcher Version gehört. Das Bauskript bricht ab, wenn sich der Inhalt ändert und die Version nicht. Die Tests in `agent/tests/test_plugin_paket.py` schlagen fehl, wenn der Ordner nicht zu den Skills passt oder der Fingerabdruck veraltet ist.
4. Ein zentrales Repo für alle Plugins sucht Denis später, wenn es mehr Plugins werden.

Die zwei neuen Ordner im Wurzelordner (`.claude-plugin/`, `plugins/`) sind durch diese Entscheidung freigegeben (AGENTS.md §3).

## Konsequenzen

- Wer den Marketplace in der Claude-App hinzufügt und „Sync automatically“ einschaltet, bekommt jede neue Version nach dem Merge auf `main` ohne Upload. Für das private Repo braucht die App die Claude-GitHub-App mit Zugriff auf das Repo.
- Jede Änderung an einem Skill braucht im selben PR eine höhere Version und den neu erzeugten Ordner. Sonst bleibt die CI rot.
- Die Skills liegen zweimal im Repo (Quelle und erzeugte Kopie). Das ist gewollt: Die Claude-App liest den Plugin-Ordner direkt. Ob ihr Sync Verknüpfungen (Symlinks) auflöst, ist nicht geprüft.
- Nicht geprüft: das Hinzufügen des Marketplace in der Claude-App und ob ein Update dort ohne Upload ankommt. Das prüft Denis (#413).
- Hochgeladene Kopien des Plugins und einzeln angelegte StepSales-Skills sind danach doppelt und werden entfernt.

## Verworfene Alternativen

- **Weiter Datei hochladen:** Handarbeit bei jeder Änderung; ob ein neuer Upload die alte Version ersetzt, ist nicht dokumentiert, und es gibt Fehlerberichte dazu.
- **Eigenes Repo für alle Plugins:** passt erst, wenn es mehr Plugins gibt. Heute bräuchte es eine Kopie der Skills in einem zweiten Repo, und die Tests hier sähen sie nicht mehr.
- **Version weglassen und Commits verfolgen:** in Claude Code möglich, für die Claude-App aber nicht beschrieben. Eine sichtbare Version macht jedes Update nachvollziehbar.
- **Symlink statt Kopie:** Claude Code löst Symlinks innerhalb eines Marketplace auf; für den Sync der Claude-App ist das nicht beschrieben.
