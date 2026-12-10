"""Baut das Claude-Plugin „stepsales“ aus den Skills unter .claude/skills (#240).

Die Skills haben genau eine Quelle: .claude/skills/<name>/. Dieses Skript kopiert sie
unverändert in ein Paket mit dem Aufbau, den Claude für Plugins erwartet
(.claude-plugin/plugin.json, skills/<name>/SKILL.md, README.md), und schreibt die Datei
stepsales.plugin (ein ZIP). Das Paket wird nicht ins Repo eingecheckt.

Aufruf: python .claude/plugin-src/build_plugin.py [Zielordner]   (Standard: ./dist-plugin)
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

SRC = Path(__file__).resolve().parent
SKILLS = SRC.parent / "skills"
# Feste Zeit, damit zwei Läufe dieselbe Datei ergeben.
ZIP_DATE = (2026, 1, 1, 0, 0, 0)


def package_files() -> dict[str, bytes]:
    """Pfad im Paket -> Inhalt, sortiert."""
    files: dict[str, bytes] = {
        ".claude-plugin/plugin.json": (SRC / "plugin.json").read_bytes(),
        "README.md": (SRC / "README.md").read_bytes(),
    }
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        root = skill_md.parent
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            files[f"skills/{root.name}/{path.relative_to(root).as_posix()}"] = path.read_bytes()
    return dict(sorted(files.items()))


def build(out_dir: Path) -> Path:
    name = json.loads((SRC / "plugin.json").read_text(encoding="utf-8"))["name"]
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{name}.plugin"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for arcname, data in package_files().items():
            info = zipfile.ZipInfo(arcname, date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    return target


if __name__ == "__main__":
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd() / "dist-plugin"
    print(f"geschrieben: {build(destination)}")
