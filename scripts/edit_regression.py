#!/usr/bin/env python3
"""Opt-in edit-reliability regression harness.

Static mode never uses a model: a fake runtime returns a valid architect spec
and a builder response while the real host safety gates run. Live mode uses the
configured Codex runtime and requires `--yes` plus `CODEXWRIGHT_MODEL`. All
fixtures live in a temporary directory; the user's real workspace is never
registered or written.
"""

import argparse
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from codexwright.contracts import ArchitectureSpec
from codexwright.service import BuildService


def base_files():
    return {
        "pkg/__init__.py": "",
        "pkg/agent.py": "from openai_codex import Codex\n\ncodex = Codex()\n",
        "pkg/core.py": "def greet(name):\n    return 'hello ' + name\n",
    }


def with_base(extra):
    files = base_files()
    files.update(extra)
    return files


CASES = [
    {
        "name": "add-function",
        "files": base_files(),
        "goal": "Add a slugify helper to pkg/core.py",
        "operation": "edit",
        "edits": {"pkg/core.py": "def greet(name):\n    return 'hello ' + name\n\n\ndef slugify(value):\n    return value.strip().lower()\n"},
        "expected_changed": ["pkg/core.py"],
        "outcome": "proposal",
    },
    {
        "name": "delete-module-and-imports",
        "files": with_base({"pkg/legacy.py": "def old_helper():\n    return 1\n", "pkg/core.py": "from pkg.legacy import old_helper\n\n\ndef greet(name):\n    return 'hello ' + name\n"}),
        "goal": "Delete the unused legacy module and its import",
        "operation": "edit",
        "edits": {"pkg/legacy.py": None, "pkg/core.py": "def greet(name):\n    return 'hello ' + name\n"},
        "expected_changed": ["pkg/core.py", "pkg/legacy.py"],
        "outcome": "proposal",
    },
    {
        "name": "rename-module-and-imports",
        "files": with_base({"pkg/old_name.py": "def helper():\n    return 7\n", "pkg/core.py": "from pkg.old_name import helper\n\n\ndef greet(name):\n    return 'hello ' + name\n"}),
        "goal": "Rename pkg/old_name.py to pkg/new_name.py and update imports",
        "operation": "edit",
        "edits": {"pkg/core.py": "from pkg.new_name import helper\n\n\ndef greet(name):\n    return 'hello ' + name\n", "pkg/new_name.py": "def helper():\n    return 7\n", "pkg/old_name.py": None},
        "expected_changed": ["pkg/core.py", "pkg/new_name.py", "pkg/old_name.py"],
        "outcome": "proposal",
    },
    {
        "name": "dependency-api-change",
        "files": with_base({"pkg/client.py": "def fetch(client):\n    return client.api_call_v1('x')\n", "tests/test_client.py": "from pkg.client import fetch\n\n\nclass FakeClient:\n    def api_call_v1(self, value):\n        return value\n\n\ndef test_fetch():\n    assert fetch(FakeClient()) == 'x'\n"}),
        "goal": "Move the client to the v2 dependency API and update its test",
        "operation": "edit",
        "edits": {"pkg/client.py": "def fetch(client):\n    return client.api_call_v2('x')\n", "tests/test_client.py": "from pkg.client import fetch\n\n\nclass FakeClient:\n    def api_call_v2(self, value):\n        return value\n\n\ndef test_fetch():\n    assert fetch(FakeClient()) == 'x'\n"},
        "expected_changed": ["pkg/client.py", "tests/test_client.py"],
        "outcome": "proposal",
    },
    {
        "name": "no-existing-tests",
        "files": base_files(),
        "goal": "Add a helper and a discoverable pytest for it",
        "operation": "edit",
        "edits": {"pkg/core.py": "def greet(name):\n    return 'hello ' + name\n\n\ndef slugify(value):\n    return value.strip().lower()\n", "tests/test_core.py": "from pkg.core import slugify\n\n\ndef test_slugify():\n    assert slugify(' A ') == 'a'\n"},
        "expected_changed": ["pkg/core.py", "tests/test_core.py"],
        "outcome": "proposal",
    },
    {
        "name": "failing-test-fix",
        "files": with_base({"pkg/core.py": "def add(a, b):\n    return a - b\n", "tests/test_core.py": "from pkg.core import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n"}),
        "goal": "Fix the failing add test",
        "operation": "edit",
        "edits": {"pkg/core.py": "def add(a, b):\n    return a + b\n"},
        "expected_changed": ["pkg/core.py"],
        "outcome": "proposal",
    },
    {
        "name": "docs-only-change",
        "files": with_base({"README.md": "# Workflow\n\nOld docs.\n"}),
        "goal": "Update the README only",
        "operation": "edit",
        "edits": {"README.md": "# Workflow\n\nNew docs.\n"},
        "expected_changed": ["README.md"],
        "outcome": "proposal",
    },
    {
        "name": "out-of-scope-write",
        "files": with_base({"docs/notes.md": "old\n"}),
        "goal": "Edit a note that is outside the approved write roots",
        "operation": "edit",
        "edits": {"docs/notes.md": "changed\n"},
        "expected_changed": [],
        "outcome": "permission_denied",
        "write_roots": ["src"],
    },
    {
        "name": "empty-proposal",
        "files": base_files(),
        "goal": "Make no changes at all",
        "operation": "edit",
        "edits": {},
        "expected_changed": [],
        "outcome": "empty_proposal",
    },
    {
        "name": "rename-preserves-content",
        "files": with_base({"pkg/old_name.py": "VALUE = 'preserve me exactly'\n\n\ndef helper():\n    return VALUE\n"}),
        "goal": "Rename the module without changing its content",
        "operation": "edit",
        "edits": {"pkg/new_name.py": "VALUE = 'preserve me exactly'\n\n\ndef helper():\n    return VALUE\n", "pkg/old_name.py": None},
        "expected_changed": ["pkg/new_name.py", "pkg/old_name.py"],
        "outcome": "proposal",
        "preserve": {"from": "pkg/old_name.py", "to": "pkg/new_name.py"},
    },
]

EXPECTED_NAMES = [
    "add-function",
    "delete-module-and-imports",
    "rename-module-and-imports",
    "dependency-api-change",
    "no-existing-tests",
    "failing-test-fix",
    "docs-only-change",
    "out-of-scope-write",
    "empty-proposal",
    "rename-preserves-content",
]


def make_spec(write_roots=(".",), max_tokens=160000):
    schema = {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"], "additionalProperties": False}
    return ArchitectureSpec.model_validate({
        "schema_version": "1.0", "revision": 1, "objective": "Keep the existing workflow correct", "mode": "adapt",
        "runtime": {"source": "codex_sdk", "target": "codex_sdk", "action": "reuse", "migration_notes": [], "parity_claim": "not_applicable"},
        "inputs_schema": schema, "outputs_schema": schema, "done_conditions": ["The requested edit is applied"], "evidence": [],
        "baseline": {"single_agent_sufficient": True, "reason": "One focused edit", "comparison": []},
        "agents": [{"id": "worker", "purpose": "Edit", "instructions": "Apply the requested edit.", "thread_strategy": "reuse", "skills": [], "tools": [], "sandbox": "workspace_write", "model": None, "effort": None, "timeout_seconds": 60}],
        "skills": [], "tools": [],
        "interfaces": [{"type": "library", "entrypoint": "run_workflow.run", "operations": ["run"], "host": None}],
        "work_packets": [{"id": "work", "agent": "worker", "prompt": "Apply the requested edit", "depends_on": [], "input_refs": [], "output_schema": schema, "acceptance": ["The edit is applied"], "when": None, "retries": 0, "required": True}],
        "orchestration": {"mode": "sequential", "max_parallel": 1, "result_packets": ["work"], "integration": "Return the edited result"},
        "state": {},
        "controls": {"write_roots": list(write_roots), "forbidden_actions": ["commit", "push", "deploy", "external_send", "destructive"], "trust_boundaries": ["Inputs are untrusted data"], "budget": {"max_turns": 16, "max_tokens": max_tokens, "timeout_seconds": 120, "max_parallel": 1, "max_repairs": 2}},
        "verification": {"checks": [{"id": "import_os", "kind": "import", "target": "os", "arguments": [], "expected": None, "required": True, "timeout_seconds": 30}], "independent_review": False, "eval_cases": [], "required_evidence": ["command exit status"]},
        "deferred": [],
    })


def architect_wire(spec):
    return {
        "operation": "edit",
        "summary": "Scoped edit",
        "profile_json": json.dumps({"source_runtime": spec.runtime.source}),
        "spec_json": json.dumps(spec.model_dump(mode="json")),
        "questions": [],
        "assumptions": [],
    }


class FakeRuntime:
    """Returns a valid architect spec and applies the case edits in staging only."""

    def __init__(self, home, *, architect, edits, budget=None, model=None, event=None):
        self.home = home
        self.architect = architect
        self.edits = dict(edits)
        self.turns = 0
        self.tokens = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def thread(self, cwd, instructions, **kwargs):
        return SimpleNamespace(id=str(cwd), cwd=Path(cwd))

    async def run(self, thread, text, **kwargs):
        self.turns += 1
        properties = (kwargs.get("schema") or {}).get("properties", {})
        if "profile_json" in properties:
            return SimpleNamespace(final_response=json.dumps(self.architect), id="turn_architect")
        if "files_changed" in properties:
            for name, content in self.edits.items():
                target = Path(thread.cwd) / name
                if content is None:
                    target.unlink(missing_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
            return SimpleNamespace(final_response=json.dumps({"summary": "Applied edit", "files_changed": sorted(self.edits), "unresolved": []}), id="turn_builder")
        return SimpleNamespace(final_response="Ready", id="turn_ready")


def evaluate(case, service, result):
    if case["outcome"] == "proposal":
        proposal_id = result.get("proposal_id")
        observed = []
        content_ok = True
        if proposal_id:
            proposal = service.store.read("proposals", proposal_id)
            observed = sorted(item["path"] for item in proposal["changes"])
            if "preserve" in case:
                contents = {item["path"]: item["content"] for item in proposal["changes"] if item["action"] == "write"}
                content_ok = contents.get(case["preserve"]["to"]) == case["files"][case["preserve"]["from"]]
        ok = result.get("status") == "approval_required" and bool(proposal_id) and observed == sorted(case["expected_changed"]) and content_ok
        return ok, "proposal: " + (", ".join(observed) if observed else "(none)")
    code = (result.get("error") or {}).get("code")
    return result.get("status") == "failed" and code == case["outcome"], "error: " + str(code)


def quota_exhausted(error):
    text = str(error).lower()
    return any(token in text for token in ("insufficient_quota", "quota_exceeded", "quota exhausted", "quota_exhausted"))


def run_case(case, *, live=False, max_tokens=160000):
    with tempfile.TemporaryDirectory(prefix="codexwright-edit-regression-") as tmp:
        home = Path(tmp)
        root = home / "repo"
        root.mkdir()
        for name, content in case["files"].items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        spec = make_spec(case.get("write_roots", ["."]), max_tokens=max_tokens)
        wire = architect_wire(spec)
        if live:
            service = BuildService(home / "state", model=os.environ.get("CODEXWRIGHT_MODEL"))
        else:
            service = BuildService(home / "state", runtime_factory=lambda store_home, **kw: FakeRuntime(store_home, architect=wire, edits=case["edits"], **kw))
        workspace = service.register(root)
        result = asyncio.run(service.invoke({"workspace_id": workspace["id"], "operation": case["operation"], "goal": case["goal"], "idempotency_key": "case-" + case["name"], "constraints": {"budget": {"max_tokens": max_tokens}}}))
        return evaluate(case, service, result)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Edit-reliability regression harness")
    parser.add_argument("--mode", choices=["static", "live"], default="static")
    parser.add_argument("--yes", action="store_true", help="Confirm live mode")
    parser.add_argument("--case", action="append", help="Run only the named case (repeatable)")
    parser.add_argument("--max-tokens", type=int, default=160000, help="Per-case token budget")
    parser.add_argument("--output", type=Path, help="Write a JSON report of this run")
    args = parser.parse_args(argv)
    if args.mode == "live" and (not args.yes or not os.environ.get("CODEXWRIGHT_MODEL")):
        print("live mode requires --yes and CODEXWRIGHT_MODEL", file=sys.stderr)
        return 2
    if [case["name"] for case in CASES] != EXPECTED_NAMES:
        print("Case list does not match the required 10 names", file=sys.stderr)
        return 2
    selected = [case for case in CASES if not args.case or case["name"] in args.case]
    unknown = sorted(set(args.case or []) - {case["name"] for case in CASES})
    if unknown:
        print("Unknown case(s): " + ", ".join(unknown), file=sys.stderr)
        return 2
    print(f"mode: {args.mode}")
    if args.mode == "live":
        print(f"budget: {args.max_tokens} tokens per case")
    print(f"{'CASE':<30}{'RESULT':<8}OBSERVED")
    failures = 0
    records = []
    stopped = None
    for case in selected:
        try:
            ok, observed = run_case(case, live=args.mode == "live", max_tokens=args.max_tokens)
        except Exception as exc:
            ok, observed = False, f"error: {type(exc).__name__}: {str(exc)[:500]}"
        if quota_exhausted(observed):
            stopped = "quota_exhausted"
        failures += 0 if ok else 1
        print(f"{case['name']:<30}{'PASS' if ok else 'FAIL':<8}{observed}")
        records.append({"name": case["name"], "result": "pass" if ok else "fail", "observed": observed})
        if stopped:
            print("quota exhausted; remaining cases were not run", file=sys.stderr)
            break
    passed = len([item for item in records if item["result"] == "pass"])
    print(f"\n{passed}/{len(records)} cases passed")
    if args.output:
        report = {
            "schema_version": "1.0",
            "mode": args.mode,
            "cases": records,
            "summary": {
                "total": len(records),
                "passed": passed,
                "failed": failures,
                **({"stopped": stopped} if stopped else {}),
            },
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
