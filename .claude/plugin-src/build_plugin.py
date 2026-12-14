"""Baut das Claude-Plugin „stepsales“ aus den Skills unter .claude/skills (#240).

Die Skills haben genau eine Quelle: .claude/skills/<name>/. Dieses Skript kopiert sie
unverändert in ein Paket mit dem Aufbau, den Claude für Plugins erwartet
(.claude-plugin/plugin.json, skills/<name>/SKILL.md, README.md), und schreibt die Datei
stepsales.plugin (ein ZIP). Das ZIP wird nicht ins Repo eingecheckt.

Mit --repo schreibt es dasselbe Paket als Ordner nach plugins/stepsales/ und den Fingerabdruck
nach .claude/plugin-src/stand.json (#413). Aus diesem Ordner verteilt der Marketplace
.claude-plugin/marketplace.json das Plugin; die Claude-App holt eine neue Version, sobald die
Version in plugin.json steigt. Der Fingerabdruck hält fest, zu welcher Version welcher Inhalt
gehört; ein Test schlägt fehl, wenn sich der Inhalt ändert und die Version nicht.

Aufruf: python .claude/plugin-src/build_plugin.py [Zielordner]   (Standard: ./dist-plugin)
        python .claude/plugin-src/build_plugin.py --repo
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

SRC = Path(__file__).resolve().parent
SKILLS = SRC.parent / "skills"
REPO = SRC.parent.parent
TREE = REPO / "plugins" / "stepsales"
STAND = SRC / "stand.json"
# Feste Zeit, damit zwei Läufe dieselbe Datei ergeben.
ZIP_DATE = (2026, 1, 1, 0, 0, 0)


def _inside(path: Path, root: Path) -> bool:
    """Wahr, wenn path ohne Verknüpfung auf dem Weg wirklich unter root liegt."""
    if path.is_symlink():
        return False
    return path.resolve().is_relative_to(root.resolve())


def package_files(exclude: Path | None = None) -> dict[str, bytes]:
    """Pfad im Paket -> Inhalt, sortiert.

    Verknüpfungen (Symlinks) werden nie mitgenommen, weder ein verknüpfter Skill-Ordner noch
    eine verknüpfte Datei: Sonst käme Inhalt von außerhalb der Skills ins Paket. exclude ist
    die Zieldatei des Pakets; sie wird übersprungen, falls der Zielordner in einem Skill liegt.
    """
    files: dict[str, bytes] = {
        ".claude-plugin/plugin.json": (SRC / "plugin.json").read_bytes(),
        "README.md": (SRC / "README.md").read_bytes(),
    }
    skip = exclude.resolve() if exclude is not None else None
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        root = skill_md.parent
        if root.is_symlink() or not _inside(skill_md, root):
            continue
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            if not _inside(path, root) or path.resolve() == skip:
                continue
            files[f"skills/{root.name}/{path.relative_to(root).as_posix()}"] = path.read_bytes()
    return dict(sorted(files.items()))


def build(out_dir: Path) -> Path:
    name = json.loads((SRC / "plugin.json").read_text(encoding="utf-8"))["name"]
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{name}.plugin"
    # Erst einsammeln, dann schreiben: Das Paket darf sich nicht selbst enthalten.
    files = package_files(exclude=target)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for arcname, data in files.items():
            info = zipfile.ZipInfo(arcname, date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    return target


def content_sha256(files: dict[str, bytes]) -> str:
    """Fingerabdruck des ganzen Pakets; in plugin.json zählt alles außer der Version mit."""
    digest = hashlib.sha256()
    for name, data in sorted(files.items()):
        if name == ".claude-plugin/plugin.json":
            manifest = json.loads(data)
            manifest.pop("version", None)
            data = json.dumps(manifest, sort_keys=True, ensure_ascii=False).encode()
        digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    return digest.hexdigest()


def version_key(version: str) -> tuple[int, ...]:
    """„0.2.0“ -> (0, 2, 0); nur Ziffern und Punkte."""
    return tuple(int(part) for part in version.split("."))


def write_tree(target: Path = TREE, stand_path: Path = STAND) -> Path:
    """Schreibt das Paket als Ordner (für den Marketplace) und den Fingerabdruck."""
    files = package_files()
    version = json.loads(files[".claude-plugin/plugin.json"])["version"]
    digest = content_sha256(files)
    if stand_path.exists():
        old = json.loads(stand_path.read_text(encoding="utf-8"))
        if version_key(version) < version_key(old["version"]):
            raise SystemExit(
                f"Version {version} ist kleiner als {old['version']}: Clients holen sie nicht (#413)."
            )
        if old["content_sha256"] != digest and version_key(version) <= version_key(old["version"]):
            raise SystemExit(
                f"Plugin geändert, Version {version} nicht höher als {old['version']}: zuerst die "
                f"Version in {SRC / 'plugin.json'} erhöhen (#413)."
            )
    # Erst vollständig daneben schreiben, dann tauschen: Bricht das Schreiben oder der Tausch
    # ab, bleibt der bisherige Ordner erhalten. Eigene Zwischenordner je Lauf, damit sich zwei
    # Läufe nicht stören (Hinweise Graphify, PR #414).
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{target.name}.neu-", dir=target.parent))
    try:
        for name, data in files.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        old_tree = Path(tempfile.mkdtemp(prefix=f".{target.name}.alt-", dir=target.parent))
        old_tree.rmdir()
        moved = False
        if target.exists():
            target.rename(old_tree)
            moved = True
        try:
            staging.rename(target)
        except BaseException:
            if moved:
                old_tree.rename(target)
            raise
        if moved:
            shutil.rmtree(old_tree, ignore_errors=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    # Fingerabdruck daneben schreiben und dann ersetzen: nie eine halbe Datei.
    stand = {"version": version, "content_sha256": digest}
    fd, tmp_name = tempfile.mkstemp(prefix=f".{stand_path.name}.", dir=stand_path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(stand, indent=2) + "\n")
        os.replace(tmp_name, stand_path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return target


if __name__ == "__main__":
    if sys.argv[1:] == ["--repo"]:
        print(f"geschrieben: {write_tree()} und {STAND}")
    else:
        destination = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd() / "dist-plugin"
        print(f"geschrieben: {build(destination)}")
