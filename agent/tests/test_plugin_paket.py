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


# --- Marketplace im Repo (#413, ADR-0034) -------------------------------------------------

MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"
TREE = REPO / "plugins" / "stepsales"
STAND = SRC_DIR / "stand.json"
REBUILD = "python .claude/plugin-src/build_plugin.py --repo"


def tree_files(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def test_marketplace_lists_the_plugin_folder() -> None:
    market = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
    assert market["name"] and market["owner"]["name"]
    [entry] = market["plugins"]
    assert entry["name"] == "stepsales"
    assert entry["source"] == "./plugins/stepsales"
    # Version nur in plugin.json, nie zusätzlich im Eintrag (sonst gilt still plugin.json).
    assert "version" not in entry


def test_plugin_folder_equals_built_package() -> None:
    """plugins/stepsales/ ist genau das Paket aus .claude/skills, nichts mehr, nichts weniger."""
    expected = load_builder().package_files()
    assert tree_files(TREE) == expected, f"Ordner veraltet: {REBUILD} ausführen"


def test_version_rises_when_content_changes() -> None:
    """Ohne neue Version holt die Claude-App eine Änderung nicht (#413)."""
    builder = load_builder()
    files = builder.package_files()
    version = json.loads(files[".claude-plugin/plugin.json"])["version"]
    stand = json.loads(STAND.read_text(encoding="utf-8"))
    current = builder.content_sha256(files)
    assert builder.version_key(version) >= builder.version_key(stand["version"]), (
        "Version kleiner als im Fingerabdruck"
    )
    if stand["content_sha256"] != current:
        assert builder.version_key(version) > builder.version_key(stand["version"]), (
            "Skills geändert, Version gleich: Version in .claude/plugin-src/plugin.json "
            f"erhöhen, dann {REBUILD}"
        )
        pytest.fail(f"Fingerabdruck veraltet: {REBUILD} ausführen")
    assert stand["version"] == version, f"Fingerabdruck veraltet: {REBUILD} ausführen"


def test_content_fingerprint_ignores_only_the_version() -> None:
    builder = load_builder()
    files = builder.package_files()
    base = builder.content_sha256(files)
    manifest = json.loads(files[".claude-plugin/plugin.json"])
    bumped = dict(files)
    bumped[".claude-plugin/plugin.json"] = json.dumps({**manifest, "version": "9.9.9"}).encode()
    assert builder.content_sha256(bumped) == base
    described = dict(files)
    described[".claude-plugin/plugin.json"] = json.dumps(
        {**manifest, "description": "anders"}
    ).encode()
    assert builder.content_sha256(described) != base  # Hinweis Graphify, PR #414
    changed = dict(files)
    some_skill = next(n for n in files if re.fullmatch(r"skills/[^/]+/SKILL\.md", n))
    changed[some_skill] += b"\n"
    assert builder.content_sha256(changed) != base


def test_rebuild_refuses_changed_content_with_same_version(tmp_path: Path) -> None:
    """--repo bricht ab, wenn sich die Skills ändern und die Version nicht (#413)."""
    builder = load_builder()
    files = builder.package_files()
    version = json.loads(files[".claude-plugin/plugin.json"])["version"]
    stand = tmp_path / "stand.json"
    stand.write_text(json.dumps({"version": version, "content_sha256": "0" * 64}))
    with pytest.raises(SystemExit, match="Version"):
        builder.write_tree(tmp_path / "tree", stand)
    stand.write_text(json.dumps({"version": "0.0.0", "content_sha256": "0" * 64}))
    builder.write_tree(tmp_path / "tree", stand)
    assert tree_files(tmp_path / "tree") == files
    assert json.loads(stand.read_text())["version"] == version


def test_rebuild_refuses_lower_version(tmp_path: Path) -> None:
    """Eine niedrigere Version holen Clients nicht; --repo bricht ab (Hinweis Graphify, PR #414)."""
    builder = load_builder()
    stand = tmp_path / "stand.json"
    stand.write_text(json.dumps({"version": "99.0.0", "content_sha256": "0" * 64}))
    with pytest.raises(SystemExit, match="kleiner"):
        builder.write_tree(tmp_path / "tree", stand)
    assert builder.version_key("0.10.0") > builder.version_key("0.9.1")


def test_failed_rebuild_keeps_previous_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bricht das Schreiben ab, bleibt der alte Plugin-Ordner ganz (Hinweis Graphify, PR #414)."""
    builder = load_builder()
    stand = tmp_path / "stand.json"
    target = tmp_path / "tree"
    builder.write_tree(target, stand)
    before = tree_files(target)
    calls = {"n": 0}
    original = Path.write_bytes

    def failing_write(self: Path, data: bytes) -> int:
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError("Platte voll")
        return original(self, data)

    monkeypatch.setattr(Path, "write_bytes", failing_write)
    with pytest.raises(OSError):
        builder.write_tree(target, stand)
    monkeypatch.undo()
    assert tree_files(target) == before
    assert sorted(p.name for p in tmp_path.iterdir()) == [".tree.lock", "stand.json", "tree"]


def test_failed_swap_restores_previous_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scheitert das Einsetzen des neuen Ordners, kommt der alte zurück (Graphify, PR #414)."""
    builder = load_builder()
    stand = tmp_path / "stand.json"
    target = tmp_path / "tree"
    builder.write_tree(target, stand)
    before = tree_files(target)
    original = Path.rename

    def failing_rename(self: Path, dest: Path) -> Path:
        if Path(dest) == target and ".neu-" in self.name:
            raise OSError("Tausch gescheitert")
        return original(self, dest)

    monkeypatch.setattr(Path, "rename", failing_rename)
    with pytest.raises(OSError):
        builder.write_tree(target, stand)
    monkeypatch.undo()
    assert tree_files(target) == before
    assert sorted(p.name for p in tmp_path.iterdir()) == [".tree.lock", "stand.json", "tree"]


def test_failed_stand_write_keeps_previous_stand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bricht das Schreiben von stand.json ab, bleibt die alte Datei ganz (Hinweis Graphify)."""
    builder = load_builder()
    stand = tmp_path / "stand.json"
    builder.write_tree(tmp_path / "tree", stand)
    # Alter Stand mit erkennbarem Ordner und niedrigerer Version, damit der Lauf bis zum
    # Tausch kommt und ein Zurücktauschen nachweisbar ist.
    (tmp_path / "tree" / "marker.txt").write_text("alt")
    stand.write_text(json.dumps({"version": "0.0.0", "content_sha256": "0" * 64}))
    before = stand.read_text()
    tree_before = tree_files(tmp_path / "tree")

    def failing_replace(src: str, dst: str) -> None:
        raise OSError("Platte voll")

    monkeypatch.setattr(builder.os, "replace", failing_replace)
    with pytest.raises(OSError):
        builder.write_tree(tmp_path / "tree", stand)
    monkeypatch.undo()
    assert stand.read_text() == before
    assert tree_files(tmp_path / "tree") == tree_before
    assert sorted(p.name for p in tmp_path.iterdir()) == [".tree.lock", "stand.json", "tree"]


def test_second_run_is_refused_while_first_holds_lock(tmp_path: Path) -> None:
    """Zwei Läufe gleichzeitig: der zweite bricht ab, statt Ordner zu tauschen (Graphify, #414)."""
    import fcntl

    builder = load_builder()
    stand = tmp_path / "stand.json"
    target = tmp_path / "tree"
    builder.write_tree(target, stand)
    before = tree_files(target)
    with open(tmp_path / ".tree.lock", "w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        with pytest.raises(SystemExit, match="anderer Lauf"):
            builder.write_tree(target, stand)
    assert tree_files(target) == before


def test_builder_loads_without_fcntl(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Unter Windows fehlt fcntl; das Skript muss trotzdem laden und bauen (Graphify, #414)."""
    import sys

    monkeypatch.setitem(sys.modules, "fcntl", None)
    builder = load_builder()
    assert builder.fcntl is None
    assert builder.build(tmp_path / "zip").is_file()
    builder.write_tree(tmp_path / "tree", tmp_path / "stand.json")
    assert (tmp_path / "tree" / ".claude-plugin" / "plugin.json").is_file()


def test_failed_stand_write_keeps_original_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scheitert das Schreiben von stand.json, kommt der echte Fehler an (Graphify, #414)."""
    builder = load_builder()
    real_fdopen = builder.os.fdopen

    class Failing:
        def __init__(self, fd: int) -> None:
            self.inner = real_fdopen(fd, "w", encoding="utf-8")

        def __enter__(self) -> Failing:
            return self

        def __exit__(self, *exc: object) -> None:
            self.inner.close()

        def write(self, text: str) -> int:
            raise ValueError("Schreibfehler")

    monkeypatch.setattr(builder.os, "fdopen", lambda fd, *a, **k: Failing(fd))
    with pytest.raises(ValueError, match="Schreibfehler"):
        builder.write_tree(tmp_path / "tree", tmp_path / "stand.json")
    assert sorted(p.name for p in tmp_path.iterdir()) == [".tree.lock"]


def test_failed_mkstemp_leaves_no_staging(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Scheitert mkstemp, bleibt kein Zwischenordner liegen (Graphify, #414)."""
    builder = load_builder()

    def failing_mkstemp(*a: object, **k: object) -> tuple[int, str]:
        raise OSError("keine Datei")

    monkeypatch.setattr(builder.tempfile, "mkstemp", failing_mkstemp)
    with pytest.raises(OSError, match="keine Datei"):
        builder.write_tree(tmp_path / "tree", tmp_path / "stand.json")
    assert sorted(p.name for p in tmp_path.iterdir()) == [".tree.lock"]
