"""DNC-Sicherung: Sperrwunsch aus der Rede der Person geht nie verloren (#28)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from stepsales_agent.dnc_guard import detects_dnc
from stepsales_agent.main import fallback_outcome, on_conversation_item
from stepsales_agent.sales_agent import CallState


# #516: Sätze aus der Tiefenprüfung vom 2026-12-17 (AL-02, AT-06), aus dem Review von PR #531
# und die bisherigen Fälle.
@pytest.mark.parametrize(
    "text",
    [
        "rufen Sie mich bitte nicht mehr an",
        "streichen Sie uns aus Ihrer Liste",
        "ich möchte keine Anrufe mehr",
        "bitte löschen Sie meine Daten",
        "nehmen Sie uns raus",
        "Rufen Sie hier nie wieder an!",
        "Rufen Sie hier bitte nicht mehr an.",
        "Rufen Sie nicht mehr an.",
        "Rufen Sie bitte nie wieder an.",
        "Unterlassen Sie bitte weitere Anrufe.",
        "Ich wünsche keine Werbeanrufe.",
        "Ich möchte von Ihnen nicht mehr kontaktiert werden.",
        "Bitte kontaktieren Sie uns nicht mehr.",
        "Wir wollen nicht mehr angerufen werden.",
        "Ich will keine Anrufe mehr von Ihnen.",
        "Nehmen Sie mich bitte aus Ihrer Datenbank.",
        "Nehmen Sie uns bitte aus dem Verteiler.",
        "Nehmen Sie uns aus Ihrem System raus.",
        "Löschen Sie uns bitte.",
        "Löschen Sie bitte unsere Firma aus Ihrem System.",
        "Tragen Sie uns bitte aus.",
        "Setzen Sie uns auf Ihre Sperrliste.",
        "Ich widerspreche der Nutzung meiner Daten für Werbung.",
        "Sie sollen hier nicht mehr anrufen.",
        "Hören Sie auf, hier anzurufen.",
        "Lassen Sie uns in Ruhe.",
        "Bitte keine Anrufe mehr.",
        "Ruf mich nicht mehr an.",
        "Ruft hier nicht mehr an.",
        "Ich verbitte mir weitere Anrufe.",
        "Bitte rufen sie uns in Zukunft nicht mehr an",
        "Ich möchte, dass Sie meine Nummer löschen.",
        "Ich möchte, dass meine Daten gelöscht werden.",
        "Bitte streichen Sie unsere Nummer aus Ihrer Kartei.",
        "Bitte nicht nochmal anrufen",
        "Nicht noch einmal anrufen bitte",
        "Wir möchten nicht angerufen werden.",
        "Ich möchte keine weiteren Anrufe von Ihnen erhalten.",
        "Rufen Sie mich bitte auch nicht wieder an.",
        "Rufen Sie mich nie mehr an",
        "Ich habe kein Interesse. Bitte rufen Sie mich nicht mehr an.",
        "rufen Sie uns nie wieder an",
        "Ich möchte nicht mehr angerufen werden",
        "Bitte nicht wieder anrufen!",
        "Keine weiteren Anrufe, danke.",
        "Nehmen Sie mich von Ihrer Liste.",
        "Löschen Sie bitte meine Nummer.",
        "Meine Nummer bitte löschen.",
        "Entfernen Sie uns bitte aus dem Verteiler.",
        "Streichen Sie meine Telefonnummer.",
        "Ich habe kein Interesse, bitte rufen Sie mich nicht mehr an.",
        "Wir haben kein Interesse, rufen Sie uns nicht mehr an",
        "Ich habe gesagt, rufen Sie mich nicht mehr an.",
        "Rufen Sie mich nicht mehr an, das gibt nur Ärger.",
        "Nicht mehr anrufen, es gibt keinen Bedarf.",
        "Rufen Sie nie wieder an, ich melde mich, wenn ich was brauche.",
        "Wegen der Anzeige rufen Sie mich nicht mehr an.",
        "Rufen Sie mich nicht mehr an, die Anzeige ist ohnehin falsch.",
        "Rufen Sie mich nicht an.",
        "Rufen Sie uns bitte nicht an.",
        "Können Sie mich von Ihrer Liste nehmen?",
        "Bitte nehmen Sie uns aus Ihrer Datenbank raus.",
        "Das ist nicht gerade angenehm, rufen Sie mich nie wieder an.",
        "Sie müssen mich nicht mehr anrufen.",
        "Keine weiteren Anrufe.",
        "Keine Werbeanrufe.",
        "Können Sie uns auf die Sperrliste setzen?",
        "Bitte auf die Sperrliste setzen.",
        "Ruf mich nicht an.",
        "Ruft mich nicht an.",
        "Bitte keine Anrufe mehr, wir haben genug Anbieter.",
        "Rufen Sie mich niemals wieder an.",
        "Rufen Sie niemals an.",
        "Rufen Sie mich, bitte, nicht mehr an.",
        "Hören Sie auf, bitte, hier anzurufen.",
        "Wie ich schon sagte, rufen Sie mich nicht mehr an.",
        "Rufen Sie mich nicht mehr an, ich melde mich.",
        "Rufen Sie mich nicht mehr an, auch nicht über die Durchwahl.",
        "Rufen Sie mich nie wieder an, das ist nicht gerade angenehm.",
        "Rufen Sie mich nicht mehr an, vor 2 Wochen habe ich das schon gesagt.",
        "Ich möchte, dass keine Anrufe mehr kommen.",
        "Sie müssen nicht mehr anrufen.",
        "Er hat gesagt, Sie sind von StepSales, rufen Sie mich nicht mehr an.",
        "Löschen Sie uns bitte die Nummer.",
        "Wir möchten auf die Sperrliste gesetzt werden.",
        "Wenn Sie mich nie wieder anrufen, bin ich zufrieden.",
        "Bitte nicht mehr anrufen da Sie mich schon dreimal angerufen haben.",
        "Ich möchte nie wieder kontaktiert werden.",
        "Löschen Sie uns bitte die Nummer, wir wollen keine Anrufe.",
        "Nehmen Sie uns wegen der Anzeige aus Ihrer Liste.",
        "Sperren Sie mich aus Ihrer Liste und korrigieren Sie nichts mehr.",
    ],
)
def test_detects_clear_dnc_requests(text: str) -> None:
    assert detects_dnc(text)


@pytest.mark.parametrize(
    "text",
    [
        "rufen Sie nicht vor 10 Uhr an",
        "rufen Sie mich nächste Woche nochmal an",
        "mein Kollege hat gesagt, man soll nicht mehr anrufen?",
        "Rufen Sie mich bitte nicht wieder an, bevor Sie das Angebot geschickt haben.",
        "Rufen Sie mich nicht mehr an dieser Nummer an, nehmen Sie die Durchwahl.",
        "Sie müssen nicht mehr anrufen, schicken Sie einfach das Angebot per Mail.",
        "Heute bitte nicht mehr anrufen, morgen gern.",
        "Bitte nicht nochmal anrufen heute, ich melde mich morgen.",
        "Sie brauchen mich nicht nochmal anrufen, ich buche das jetzt direkt.",
        "Wir bekommen über Indeed keine Anrufe von Bewerbern.",
        "Auf die Anzeige kamen keine weiteren Anrufe.",
        "Wir haben die Stelle von der Liste genommen.",
        "Ich habe das Angebot aus der Liste gewählt.",
        "Können Sie unsere Nummer in der Anzeige löschen? Die ist falsch.",
        "Meine Daten bitte löschen und neu anlegen, die Adresse stimmt nicht.",
        "Streichen Sie uns den Rabatt nicht.",
        "Bei uns will keiner mehr anrufen, die Bewerber schreiben nur noch.",
        "Die Bewerber rufen nicht mehr an, seit die Anzeige offline ist.",
        "Wenn Sie nicht mehr anrufen, weiß ich ja nicht, ob das Angebot kommt.",
        "Rufen Sie uns nicht an, wir rufen Sie an, wenn das Budget steht.",
        "Ich habe kein Interesse.",
        "Rufen Sie mich am Donnerstag an.",
        "Können Sie mich nächste Woche nochmal anrufen?",
        "Das ist gerade schlecht, rufen Sie später an.",
        "Schicken Sie mir bitte die Unterlagen.",
        "Löschen Sie meine alte Anzeige, die ist erledigt.",
        "Löschen Sie meine Datenbank-Einträge zur Stelle.",
        "Entfernen Sie unsere Datenschutzerklärung nicht.",
        "Kein Interesse, danke, auf Wiederhören.",
        "Wir stehen auf der Robinsonliste.",
        "Was ist denn eine Sperrliste?",
        "Wir nehmen keine Anrufe mehr entgegen.",
        "Rufen Sie mich jetzt nicht an, ich bin gerade im Termin.",
        "Sie haben mich nie angerufen.",
        "Ich widerspreche nicht der Nutzung meiner Daten für Werbung.",
        "Wir haben keine Anrufe mehr.",
        "Ich habe keine Anrufe erhalten.",
        "Rufen Sie mich nicht mehr an, wenn Sie kein passendes Angebot haben.",
        "Rufen Sie mich nicht wieder an, bitte, bevor Sie das Angebot schicken.",
        "Bitte nicht nochmal anrufen, heute.",
        "Rufen Sie mich nicht an, ich bin gerade im Termin.",
        "Er hat gesagt, rufen Sie mich nicht mehr an.",
        "Können Sie mich mit einer anderen Linie verbinden?",
        "Rufen Sie bitte die andere Linie an.",
        "Löschen Sie uns bitte den Termin.",
        "Rufen Sie mich nicht mehr an wenn Sie kein passendes Angebot haben.",
        "Ich wurde nie kontaktiert.",
        "Wir sind auf der Robinsonliste eingetragen.",
        "Wir wurden schon auf die Sperrliste gesetzt.",
        "Löschen Sie uns die Nummer aus der Anzeige.",
        "Wenn Sie mich nicht mehr anrufen würden, wäre das schade.",
        None,
        "",
    ],
)
def test_ignores_non_dnc(text: str | None) -> None:
    assert not detects_dnc(text)


def _item(role: str, text: str) -> SimpleNamespace:
    return SimpleNamespace(role=role, text_content=text)


def test_user_dnc_turns_fallback_into_dnc() -> None:
    technical = {"outcome": "failed", "reason": "x"}
    on_conversation_item(_item("user", "Bitte rufen Sie mich nicht mehr an"), technical)
    technical.update(outcome="failed", reason="Zeitlimit")  # späteres Update darf es nicht kippen
    assert fallback_outcome(technical, CallState())[0] == "dnc_requested"


def test_agent_speech_never_triggers_dnc() -> None:
    technical = {"outcome": "failed", "reason": "x"}
    on_conversation_item(_item("assistant", "Wir rufen Sie nicht mehr an."), technical)
    assert fallback_outcome(technical, CallState()) == ("failed", "x")
