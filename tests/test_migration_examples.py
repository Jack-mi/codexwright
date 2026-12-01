"""Run the executable migration fixtures and check llms.txt local links."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = ROOT / "examples" / "migrations"
FRAMEWORKS = ["crewai", "langgraph", "claude-agent-sdk"]
REPO_BLOB_PREFIX = "https://github.com/Jack-mi/codexwright/blob/main/"
REPO_ROOT_URL = "https://github.com/Jack-mi/codexwright"


def _markdown_links(text):
    return re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", text)


def _heading_slug(raw_heading):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw_heading)
    text = re.sub(r"[`*~]", "", text).strip().lower()
    text = re.sub(r"[^\w -]", "", text)
    return text.replace(" ", "-")


def _markdown_anchors(path):
    anchors = set()
    counts = {}
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not match:
            continue
        base = _heading_slug(match.group(1))
        if not base:
            continue
        seen = counts.get(base, 0)
        counts[base] = seen + 1
        anchors.add(base if seen == 0 else f"{base}-{seen}")
    return anchors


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
    links = _markdown_links(text)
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


def test_docs_llms_txt_exists_and_links_resolve():
    docs_root = ROOT / "docs"
    docs_llms = docs_root / "llms.txt"
    assert docs_llms.is_file()
    links = _markdown_links(docs_llms.read_text(encoding="utf-8"))
    assert links, "docs/llms.txt should contain links"
    for link in links:
        if link.startswith("#"):
            continue
        if re.match(r"^[a-z][a-z0-9+.-]*://", link, flags=re.IGNORECASE):
            if link.startswith(REPO_BLOB_PREFIX):
                rel_target = link[len(REPO_BLOB_PREFIX) :].split("#", 1)[0]
                assert rel_target and (ROOT / rel_target).exists(), link
            continue
        target = link.split("#", 1)[0]
        assert target, link
        assert (docs_root / target).exists(), link


def test_markdown_heading_anchors_exist():
    sources = [
        ROOT / "llms.txt",
        ROOT / "README.md",
        ROOT / "docs" / "index.md",
        ROOT / "docs" / "llms.txt",
    ]
    checked = []
    for source in sources:
        for link in _markdown_links(source.read_text(encoding="utf-8")):
            if "#" not in link:
                continue
            base, anchor = link.split("#", 1)
            assert anchor, (source, link)
            target_file = None
            if not base:
                target_file = source
            elif not re.match(r"^[a-z][a-z0-9+.-]*://", base, flags=re.IGNORECASE):
                target_file = (source.parent / base).resolve()
            elif base.rstrip("/") == REPO_ROOT_URL:
                target_file = ROOT / "README.md"
            elif base.startswith(REPO_BLOB_PREFIX):
                target_file = ROOT / base[len(REPO_BLOB_PREFIX) :]
            if target_file is not None and target_file.suffix.lower() == ".md":
                assert target_file.is_file(), (source, link)
                assert anchor in _markdown_anchors(target_file), (source, link)
                checked.append((source.name, target_file.name, anchor))
    assert ("llms.txt", "README.md", "use") in checked


def test_docs_relative_links_exist():
    paths = [ROOT / "docs" / "index.md", *sorted((ROOT / "docs" / "migrations").glob("*.md"))]
    for path in paths:
        for link in _markdown_links(path.read_text(encoding="utf-8")):
            if link.startswith("#") or re.match(r"^[a-z][a-z0-9+.-]*://", link, flags=re.IGNORECASE):
                continue
            target = link.split("#", 1)[0]
            assert target, (path, link)
            assert (path.parent / target).exists(), (path, link)
