"""Keep every distributed copy of every Skill byte-identical."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.5.0"
SKILLS = (
    "codexwright",
    "codexwright-build",
    "codexwright-eval",
    "codexwright-deploy",
    "codexwright-observe",
)
ROOTS = (
    ROOT / "skills",
    ROOT / "src" / "codexwright" / "skill",
    ROOT / "adapters" / "codex" / "skills",
    ROOT / "adapters" / "claude-code" / "skills",
)
COPIES = [root / name / "SKILL.md" for name in SKILLS for root in ROOTS]


def _files(root, name):
    directory = root / name
    return {path.relative_to(directory): path.read_bytes()
            for path in sorted(directory.rglob("*.md"))}


def test_all_skill_copies_are_byte_identical():
    for name in SKILLS:
        bodies = [_files(root, name) for root in ROOTS]
        assert all(body == bodies[0] for body in bodies), name


def test_skill_reference_links_resolve():
    for path in COPIES:
        body = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\((references/[^)]+)\)", body):
            assert (path.parent / target).is_file(), (path, target)


def test_recipe_catalog_matches_builder_reference():
    installed = ROOT / "skills" / "codexwright" / "references" / "recipes.md"
    builder = ROOT / "src" / "codexwright" / "references" / "recipes.md"
    assert installed.read_bytes() == builder.read_bytes()


def test_skill_records_version_metadata_and_update_instruction():
    text = COPIES[0].read_text(encoding="utf-8")
    assert f'version: "{VERSION}"' in text
    assert "## Version check" in text
    assert "codexwright update" in text
    for path in COPIES:
        body = path.read_text(encoding="utf-8")
        assert f'version: "{VERSION}"' in body, path
        assert "metadata:" in body and "requires:" in body, path
        assert "bins: [codexwright]" in body, path
        assert f'codexwright: ">={VERSION}"' in body, path
        assert "mcp_tools: [" in body, path
