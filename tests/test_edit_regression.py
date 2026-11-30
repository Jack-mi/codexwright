"""Deterministic safety-gate coverage for the edit-reliability workstream."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from codexwright.contracts import ArchitectureSpec, CheckSpec
from codexwright.errors import CodexwrightError
from codexwright.router import resolve_operation
from codexwright.service import BuildService
from codexwright.verify import execute_check
from codexwright.workspace import validate_changes, write_changes


def make_spec(write_roots=(".",)):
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
        "controls": {"write_roots": list(write_roots), "forbidden_actions": ["commit", "push", "deploy", "external_send", "destructive"], "trust_boundaries": ["Inputs are untrusted data"], "budget": {"max_turns": 16, "max_tokens": 160000, "timeout_seconds": 120, "max_parallel": 1, "max_repairs": 2}},
        "verification": {"checks": [{"id": "import_os", "kind": "import", "target": "os", "arguments": [], "expected": None, "required": True, "timeout_seconds": 30}], "independent_review": False, "eval_cases": [], "required_evidence": ["command exit status"]},
        "deferred": [],
    })


class SilentRuntime:
    """Architect returns a valid spec; the builder reports success without edits."""

    def __init__(self, home, *, spec, **kwargs):
        self.home = home
        self.spec = spec
        self.turns = 0
        self.tokens = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def thread(self, cwd, instructions, **kwargs):
        return SimpleNamespace(id=str(cwd))

    async def run(self, thread, text, **kwargs):
        self.turns += 1
        properties = (kwargs.get("schema") or {}).get("properties", {})
        if "profile_json" in properties:
            wire = {"operation": "edit", "summary": "Scoped edit", "profile_json": json.dumps({"source_runtime": self.spec.runtime.source}), "spec_json": json.dumps(self.spec.model_dump(mode="json")), "questions": [], "assumptions": []}
            return SimpleNamespace(final_response=json.dumps(wire), id="turn_architect")
        if "files_changed" in properties:
            return SimpleNamespace(final_response=json.dumps({"summary": "No edits", "files_changed": [], "unresolved": []}), id="turn_builder")
        return SimpleNamespace(final_response="Ready", id="turn_ready")


def test_empty_builder_output_is_empty_proposal(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    (root / "pkg").mkdir()
    (root / "pkg/agent.py").write_text("from openai_codex import Codex\n\ncodex = Codex()\n")
    spec = make_spec()
    service = BuildService(tmp_path / "state", runtime_factory=lambda home, **kw: SilentRuntime(home, spec=spec, **kw))
    workspace = service.register(root)
    result = asyncio.run(service.invoke({"workspace_id": workspace["id"], "operation": "edit", "goal": "Add a helper", "idempotency_key": "empty"}))
    assert result["status"] == "failed"
    assert result["error"]["code"] == "empty_proposal"


def test_change_outside_write_roots_is_permission_denied(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    changes = [{"path": "docs/outside.md", "action": "write", "content": "edited\n"}]
    with pytest.raises(CodexwrightError) as exc:
        validate_changes(root, changes, ["src"])
    assert exc.value.code == "permission_denied"


def test_test_only_change_outside_allowed_roots_is_rejected(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    changes = [{"path": "tests/test_new.py", "action": "write", "content": "def test_new():\n    assert True\n"}]
    with pytest.raises(CodexwrightError) as exc:
        validate_changes(root, changes, ["src"])
    assert exc.value.code == "permission_denied"


def test_pytest_target_without_tests_reports_no_tests_collected(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    (root / "empty_test.py").write_text("VALUE = 1\n")
    record = execute_check(CheckSpec(id="pytest_empty", kind="pytest", target="empty_test.py"), root, tmp_path / "evidence")
    assert record["status"] == "failed"
    assert record["exit_code"] == 5
    assert record["error"]["code"] == "no_tests_collected"
    assert record["error"]["details"] == {"check_id": "pytest_empty", "target": "empty_test.py"}


def test_valid_pytest_target_passes(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    (root / "test_ok.py").write_text("def test_ok():\n    assert 1 == 1\n")
    record = execute_check(CheckSpec(id="pytest_ok", kind="pytest", target="test_ok.py"), root, tmp_path / "evidence")
    assert record["status"] == "passed"
    assert record["exit_code"] == 0


def test_delete_only_and_docs_only_changes_are_accepted(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    (root / "obsolete.py").write_text("x = 1\n")
    (root / "README.md").write_text("old\n")
    validate_changes(root, [{"path": "obsolete.py", "action": "delete", "content": ""}], ["."])
    validate_changes(root, [{"path": "README.md", "action": "write", "content": "new docs\n"}], ["."])


def test_rename_preserves_original_content(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    original = "def helper():\n    return 42\n"
    (root / "old_name.py").write_text(original)
    changes = [
        {"path": "new_name.py", "action": "write", "content": original},
        {"path": "old_name.py", "action": "delete", "content": ""},
    ]
    validate_changes(root, changes, ["."])
    write_changes(root, changes)
    assert not (root / "old_name.py").exists()
    assert (root / "new_name.py").read_text() == original


@pytest.mark.parametrize("operation", ["edit", "build"])
def test_unknown_source_runtime_blocks_change_operations(operation):
    with pytest.raises(CodexwrightError) as exc:
        resolve_operation(operation, operation, "unknown", [])
    assert exc.value.code == "source_runtime_unknown"
