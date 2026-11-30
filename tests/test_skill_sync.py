"""Keep every distributed copy of the Skill byte-identical."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.5.0"
COPIES = [
    ROOT / "skills" / "codexwright" / "SKILL.md",
    ROOT / "src" / "codexwright" / "skill" / "SKILL.md",
    ROOT / "adapters" / "codex" / "skills" / "codexwright" / "SKILL.md",
    ROOT / "adapters" / "claude-code" / "skills" / "codexwright" / "SKILL.md",
]


def test_all_skill_copies_are_byte_identical():
    bodies = [path.read_bytes() for path in COPIES]
    assert all(body == bodies[0] for body in bodies)


def test_skill_records_version_and_update_instruction():
    text = COPIES[0].read_text(encoding="utf-8")
    assert f'version: "{VERSION}"' in text
    assert "## Version check" in text
    assert "codexwright update" in text
