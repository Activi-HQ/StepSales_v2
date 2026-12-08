"""SIP-Vorlagen (#18): gültiges JSON, keine Zugangsdaten, richtiger Agent."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from stepsales_agent.config import INBOUND_AGENT_NAME

DIR = Path(__file__).resolve().parents[2] / "telephony" / "livekit"
FILES = sorted(DIR.glob("*.template.json"))


def test_templates_exist() -> None:
    names = {f.name for f in FILES}
    assert names == {
        "outbound-trunk.template.json",
        "inbound-trunk.template.json",
        "dispatch-rule.template.json",
    }


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_valid_json_without_secrets(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    json.loads(text)
    assert not re.search(r"auth_(username|password)|password|secret", text, re.I)
    # echte Nummern gehören nicht ins Repo, nur Platzhalter
    assert not re.search(r"\+\d{6,}", text)


def test_dispatch_targets_inbound_agent() -> None:
    rule = json.loads((DIR / "dispatch-rule.template.json").read_text(encoding="utf-8"))
    agents = rule["dispatch_rule"]["room_config"]["agents"]
    assert [a["agent_name"] for a in agents] == [INBOUND_AGENT_NAME]


def test_inbound_trunk_restricted_until_pilot() -> None:
    trunk = json.loads((DIR / "inbound-trunk.template.json").read_text(encoding="utf-8"))["trunk"]
    assert trunk["allowed_numbers"], "bis zum Pilot nur Testnummern"
    assert trunk["allowed_addresses"], "nur FusionPBX darf einliefern"
