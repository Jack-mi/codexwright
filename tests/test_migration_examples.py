"""Run the executable migration fixtures and check llms.txt local links."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = ROOT / "examples" / "migrations"
FRAMEWORKS = ["crewai", "langgraph", "claude-agent-sdk"]


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read_cases(framework):
    cases = json.loads(
        (MIGRATIONS / framework / "cases.json").read_text(encoding="utf-8")
    )
    assert isinstance(cases, list) and cases, framework
    return cases


@pytest.mark.parametrize(
    "framework", FRAMEWORKS, ids=[name.replace("-", "_") for name in FRAMEWORKS]
)
def test_golden_cases_match(framework):
    folder = MIGRATIONS / framework
    module_name = framework.replace("-", "_")
    old = _load(folder / "old.py", "old_" + module_name)
    golden = _load(folder / "golden.py", "golden_" + module_name)
    golden_source = (folder / "golden.py").read_text(encoding="utf-8")
    assert "import codexwright" not in golden_source
    assert "from codexwright" not in golden_source

    for case in _read_cases(framework):
        expected = case["expected"]
        got_old = old.handle(case["input"])
        got_golden = golden.handle(case["input"])
        assert got_old == expected, case["id"]
        assert got_golden == expected, case["id"]
        assert got_old == got_golden, case["id"]


def test_llms_txt_relative_links_exist():
    text = (ROOT / "llms.txt").read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)]+)\)", text)
    relative = [
        link
        for link in links
        if not re.match(r"^[a-z][a-z0-9+.-]*://", link, flags=re.IGNORECASE)
    ]
    assert relative, "llms.txt should link local docs"
    for link in relative:
        target = link.split("#", 1)[0]
        assert target, link
        assert (ROOT / target).exists(), link


def test_docs_relative_links_exist():
    paths = [ROOT / "docs" / "index.md", *sorted((ROOT / "docs" / "migrations").glob("*.md"))]
    for path in paths:
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if link.startswith("#") or re.match(r"^[a-z][a-z0-9+.-]*://", link, flags=re.IGNORECASE):
                continue
            target = link.split("#", 1)[0]
            assert target, (path, link)
            assert (path.parent / target).exists(), (path, link)
