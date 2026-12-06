import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ("docs/harness-capabilities.md", "docs/capability-recipes.md", "docs/evaluation-and-operations.md")
PATTERN = re.compile(r"<!--\s*sources:\s*(.+?)\s*-->")


def test_every_documented_source_path_exists():
    for name in DOCS:
        match = PATTERN.search((ROOT / name).read_text())
        assert match, name
        listed = [item.strip() for item in match.group(1).split(",") if item.strip()]
        assert listed, name
        for item in listed:
            assert (ROOT / item).is_file(), (name, item)
