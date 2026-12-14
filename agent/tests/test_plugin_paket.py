"""Tests für das Claude-Plugin „stepsales“ (#240): Das Paket wird aus .claude/skills gebaut."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS_DIR = REPO / ".claude" / "skills"
SRC_DIR = REPO / ".claude" / "plugin-src"
BUILD_SCRIPT = SRC_DIR / "build_plugin.py"

SECRET_PATTERNS = [
    re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{20,}"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\bpat[A-Za-z0-9]{14}\.[A-Za-z0-9]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def load_builder() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_plugin", BUILD_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def repo_skills() -> list[str]:
    return sorted(p.parent.name for p in SKILLS_DIR.glob("*/SKILL.md"))


@pytest.fixture(scope="module")
def package(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("plugin")
    return load_builder().build(out)


def test_package_is_named_after_the_plugin(package: Path) -> None:
    assert package.name == "stepsales.plugin" and package.is_file()


def test_manifest_is_valid(package: Path) -> None:
    with zipfile.ZipFile(package) as z:
        manifest = json.loads(z.read(".claude-plugin/plugin.json"))
    source = json.loads((SRC_DIR / "plugin.json").read_text(encoding="utf-8"))
    assert manifest == source
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", manifest["name"])
    assert manifest["name"] == "stepsales"
    assert re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
    assert manifest["description"] and manifest["author"]["name"]


def test_every_repo_skill_is_in_the_package_unchanged(package: Path) -> None:
    with zipfile.ZipFile(package) as z:
        packed = sorted(
            n.split("/")[1] for n in z.namelist() if re.fullmatch(r"skills/[^/]+/SKILL\.md", n)
        )
        assert packed == repo_skills() and packed
        for name in packed:
            original = (SKILLS_DIR / name / "SKILL.md").read_bytes()
            assert z.read(f"skills/{name}/SKILL.md") == original


def test_skill_name_matches_its_folder() -> None:
    for name in repo_skills():
        text = (SKILLS_DIR / name / "SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"---\n(.*?)\n---\n", text, re.S)
        assert front, name
        declared = re.search(r'^name:\s*"?([a-z0-9\-]+)"?\s*$', front.group(1), re.M)
        assert declared and declared.group(1) == name


def test_package_holds_only_expected_files(package: Path) -> None:
    with zipfile.ZipFile(package) as z:
        names = z.namelist()
    allowed = re.compile(r"(\.claude-plugin/plugin\.json|README\.md|skills/[a-z0-9\-]+/.+)")
    assert all(allowed.fullmatch(n) for n in names), names
    assert not any(".env" in n or n.endswith(".py") for n in names)


def test_readme_names_every_skill(package: Path) -> None:
    with zipfile.ZipFile(package) as z:
        readme = z.read("README.md").decode("utf-8")
    for name in repo_skills():
        assert f"`{name}`" in readme, name


def test_package_contains_no_secret(package: Path) -> None:
    with zipfile.ZipFile(package) as z:
        for name in z.namelist():
            text = z.read(name).decode("utf-8")
            for pattern in SECRET_PATTERNS:
                assert not pattern.search(text), (name, pattern.pattern)


def test_build_is_reproducible(tmp_path: Path) -> None:
    builder = load_builder()
    first = hashlib.sha256(builder.build(tmp_path / "a").read_bytes()).hexdigest()
    second = hashlib.sha256(builder.build(tmp_path / "b").read_bytes()).hexdigest()
    assert first == second


def fake_skill(skills: Path, name: str = "probe-skill") -> Path:
    root = skills / name
    root.mkdir(parents=True)
    (root / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Probe\n---\n", encoding="utf-8"
    )
    return root


def packed_names(package: Path) -> list[str]:
    with zipfile.ZipFile(package) as z:
        return z.namelist()


def test_symlinked_file_is_not_packaged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    builder = load_builder()
    skills = tmp_path / "skills"
    root = fake_skill(skills)
    outside = tmp_path / "geheim.txt"
    outside.write_text("nicht fuer das Paket", encoding="utf-8")
    (root / "verknuepfung.txt").symlink_to(outside)
    monkeypatch.setattr(builder, "SKILLS", skills)
    names = packed_names(builder.build(tmp_path / "out"))
    assert "skills/probe-skill/SKILL.md" in names
    assert "skills/probe-skill/verknuepfung.txt" not in names


def test_symlinked_skill_folder_is_not_packaged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    builder = load_builder()
    skills = tmp_path / "skills"
    fake_skill(skills)
    elsewhere = fake_skill(tmp_path / "woanders", "fremder-skill")
    (skills / "fremder-skill").symlink_to(elsewhere, target_is_directory=True)
    monkeypatch.setattr(builder, "SKILLS", skills)
    names = packed_names(builder.build(tmp_path / "out"))
    assert not any(n.startswith("skills/fremder-skill/") for n in names)


def test_package_never_contains_itself(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    builder = load_builder()
    skills = tmp_path / "skills"
    root = fake_skill(skills)
    monkeypatch.setattr(builder, "SKILLS", skills)
    # Zielordner liegt in einem Skill-Ordner; zweimal bauen, damit schon ein altes Paket dort liegt.
    builder.build(root)
    names = packed_names(builder.build(root))
    assert "skills/probe-skill/stepsales.plugin" not in names
    assert "skills/probe-skill/SKILL.md" in names
