"""Mail-Vorlagen nennen Marke und Firma einheitlich (#66, ADR-0017)."""

from __future__ import annotations

import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[2] / "airtable" / "mail-vorlagen.md"
BRAND = "StepSales, eine Marke der Step2Job GmbH"
IDS = {
    "offer_v1",
    "recap_v1",
    "material_v1",
    "fu1_v1",
    "fu2_v1",
    "fu3_v1",
    "payment_link_v1",
    "payment_confirmation_v1",
    "post_sale_request_v1",
    "appointment_confirmation_v1",
}


def _templates() -> dict[str, str]:
    text = DOC.read_text(encoding="utf-8")
    found = re.findall(
        r"## `(\w+)` \(\w+\)\n\n\*\*Betreff:\*\* [^\n]*\n\n```text\n(.*?)\n```", text, re.S
    )
    return dict(found)


def test_all_templates_documented() -> None:
    assert set(_templates()) == IDS


def test_every_template_names_brand_and_signature() -> None:
    for vid, body in _templates().items():
        assert body.endswith(f"{{{{absender_name}}}}\n{BRAND}\n\n{{{{signatur}}}}"), vid


def test_offer_and_payment_name_contract_partner() -> None:
    t = _templates()
    assert "Vertragspartner und Rechnungssteller ist die Step2Job GmbH" in t["offer_v1"]
    assert "Rechnungssteller ist die Step2Job GmbH" in t["payment_link_v1"]


def test_payment_link_names_only_offered_payment_methods() -> None:
    """Karte und Überweisung; SEPA-Lastschrift bleibt aus (#138, Owner 2026-12-05)."""
    body = _templates()["payment_link_v1"]
    assert "per Karte oder Überweisung" in body
    assert "SEPA" not in body
    assert "{{link}}" in body
