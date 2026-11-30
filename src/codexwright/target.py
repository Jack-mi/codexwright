"""Prepare runnable SDK projects and derive actual file proposals from staged work."""

import json
import time
from pathlib import Path

from . import __version__
from .errors import CodexwrightError
from .extensions import default_manifest
from .workspace import relative_file


def scaffold(root, spec):
    root = Path(root)
    template_root = Path(__file__).parent / "templates"
    files = {
        "__init__.py": '"""Standalone Codex SDK workflow package."""\n',
        "architecture.json": json.dumps(spec.model_dump(mode="json"), ensure_ascii=False, indent=2),
        "workflow.build.json": json.dumps(
            {
                "schema_version": "1.0",
                "builder": "codexwright",
                "builder_version": __version__,
                "spec_schema_version": spec.schema_version,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            },
            indent=2,
        )
        + "\n",
        "workflow.extensions.json": json.dumps(default_manifest(), indent=2) + "\n",
        "run_workflow.py": (template_root / "run_workflow.py").read_text(),
        "execution.py": (template_root / "execution.py").read_text(),
        "pyproject.toml": '[build-system]\nrequires = ["setuptools>=75"]\nbuild-backend = "setuptools.build_meta"\n\n[project]\nname = "generated-codex-workflow"\nversion = "0.1.0"\nrequires-python = ">=3.10"\ndependencies = ["openai-codex==0.167.0", "jsonschema>=4.26,<5", "mcp==2.3.0", "tomli>=2,<3; python_version < \'3.11\'"]\n\n[tool.setuptools]\npackages = ["codex_workflow"]\n\n[tool.setuptools.package-dir]\ncodex_workflow = "."\n\n[tool.setuptools.package-data]\ncodex_workflow = ["architecture.json", "*.json", "skills/**/*.md", "skills/**/*.py", "tools/*.py"]\n\n[project.scripts]\nmas = "codex_workflow.run_workflow:main"\n',
        "README.md": '# Generated Codex SDK Workflow\n\nInstall this project in an isolated Python environment. Run `python run_workflow.py run --input request.json`, inspect with `status`, and validate with `verify`. `recover` reconciles a retained interrupted run before any safe read-only retry; unknown writes are never replayed automatically. `python run_workflow.py serve` exposes task-level MCP tools. MCP write execution and recovery require a host-injected trusted human approval handler; standalone stdio blocks writes without it, and read-only runs need no write approval. `eval` runs a dataset, `compare` diffs reports, `analyze` clusters failures, `info` reports build and extension metadata, and `trace`/`cost` export run evidence. ArchitectureSpec selects the default host DAG, bounded iterative refinement, or read-only native subagents. Native descendant token usage is explicitly unmeasured by public SDK 0.167 and must not be treated as a whole-tree budget. Credentials are managed by Codex, never by this project.\n\nDeploy with Docker: `docker build -t <name> . && docker run --rm -v "$PWD/state:/state" <name> --help`. The image sets `WORKFLOW_STATE_DIR=/state` and runs `healthcheck.py` as its health check. `.github/workflows/ci.yml` installs the package, runs `pytest` when `tests/` exists, runs `mas eval --dataset tests/eval.json --min-pass-rate 1.0` when `tests/eval.json` exists, and then runs `python healthcheck.py`. `healthcheck.py` confirms `architecture.json` targets the Codex SDK and that the generated package imports.\n',
        "Dockerfile": 'FROM python:3.13-slim\n\nWORKDIR /app\nCOPY . .\nRUN pip install --no-cache-dir .\n\nENV WORKFLOW_STATE_DIR=/state\nVOLUME ["/state"]\nHEALTHCHECK CMD python healthcheck.py\n\nENTRYPOINT ["mas"]\nCMD ["--help"]\n',
        ".dockerignore": '.git\n.venv\n__pycache__\n*.pyc\n.pytest_cache\n.workflow-runs\nartifacts\n.env*\n',
        "healthcheck.py": '''"""Verify the deployed workflow package loads and targets the Codex SDK."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    try:
        spec = json.loads((ROOT / "architecture.json").read_text(encoding="utf-8"))
        assert spec["runtime"]["target"] == "codex_sdk", "runtime target is not codex_sdk"
        sys.path.insert(0, str(ROOT))
        try:
            import run_workflow  # noqa: F401
        finally:
            sys.path.pop(0)
    except Exception as exc:
        print(f"healthcheck failed: {exc}")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
''',
        ".github/workflows/ci.yml": '''name: CI
on:
  push:
  pull_request:
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install . pytest
      - if: hashFiles('tests/**') != ''
        run: python -m pytest -q
      - if: hashFiles('tests/eval.json') != ''
        run: mas eval --dataset tests/eval.json --min-pass-rate 1.0
      - run: python healthcheck.py
''',
    }
    if any(interface.type == "mcp" for interface in spec.interfaces):
        files["mcp_server.py"] = (template_root / "mcp_server.py").read_text()
    if spec.tools:
        files["tool_server.py"] = (template_root / "tool_server.py").read_text()
    for skill in spec.skills:
        name = f"skills/{skill.name}/SKILL.md"
        files[name] = f"---\nname: {skill.name}\ndescription: {json.dumps(skill.trigger)}\n---\n\n{skill.procedure}\n"
    files = {name: content for name, content in files.items() if any(scope == "." or name == scope or name.startswith(scope.rstrip("/") + "/") for scope in spec.controls.write_roots)}
    for name, content in files.items():
        destination = relative_file(root, name, writable=True)
        if spec.runtime.action == "migrate" and destination.exists() and name in {"README.md", "pyproject.toml"}:
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
    return files


def staged_changes(root, before, after):
    changes = []
    for name in sorted(set(before["files"]) | set(after["files"])):
        old = before["files"].get(name)
        new = after["files"].get(name)
        if old == new:
            continue
        if new is None:
            changes.append({"path": name, "action": "delete", "content": ""})
        else:
            try:
                content = relative_file(root, name).read_text(encoding="utf-8")
            except UnicodeError as exc:
                raise CodexwrightError("unsupported_change", "Binary changes require a separate reviewed asset flow") from exc
            changes.append({"path": name, "action": "write", "content": content})
    return changes
