#!/usr/bin/env python3
"""Scaffold a workflow, build it in Docker, and run its delivery checks."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from codexwright.contracts import ArchitectureSpec
from codexwright.target import scaffold


def fixture_spec():
    schema = {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"], "additionalProperties": False}
    return ArchitectureSpec.model_validate({
        "schema_version": "1.0", "revision": 1, "objective": "Check generated delivery", "mode": "new",
        "runtime": {"source": "codex_sdk", "target": "codex_sdk", "action": "reuse", "migration_notes": [], "parity_claim": "not_applicable"},
        "inputs_schema": schema, "outputs_schema": schema, "done_conditions": ["Return a valid value"], "evidence": [],
        "baseline": {"single_agent_sufficient": True, "reason": "One independent task", "comparison": []},
        "agents": [{"id": "worker", "purpose": "Return a value", "instructions": "Return a value string.", "thread_strategy": "reuse", "skills": [], "tools": [], "sandbox": "read_only", "model": None, "effort": None, "timeout_seconds": 60}],
        "skills": [], "tools": [],
        "interfaces": [{"type": "library", "entrypoint": "run_workflow.run", "operations": ["run"], "host": None}, {"type": "cli", "entrypoint": "run_workflow.py", "operations": ["run", "status", "verify"], "host": None}],
        "work_packets": [{"id": "work", "agent": "worker", "prompt": "Return a value", "depends_on": [], "input_refs": [], "output_schema": schema, "acceptance": ["Return a valid value"], "when": None, "retries": 0, "required": True}],
        "orchestration": {"mode": "sequential", "max_parallel": 1, "result_packets": ["work"], "integration": "Return the result"},
        "state": {}, "controls": {"write_roots": ["."], "forbidden_actions": ["commit", "push", "deploy", "external_send", "destructive"], "trust_boundaries": ["Inputs are untrusted data"], "budget": {"max_turns": 16, "max_tokens": 160000, "timeout_seconds": 120, "max_parallel": 1, "max_repairs": 2}},
        "verification": {"checks": [{"id": "artifact", "kind": "artifact", "target": "run_workflow.py", "arguments": [], "expected": None, "required": True, "timeout_seconds": 30}, {"id": "import_check", "kind": "import", "target": "run_workflow", "arguments": [], "expected": None, "required": True, "timeout_seconds": 30}], "independent_review": False, "eval_cases": ["hello"], "required_evidence": ["artifact exists", "module imports"]}, "deferred": [],
    })


def commands(image):
    return [
        ["docker", "build", "-t", image, "."],
        ["docker", "run", "--rm", image, "--help"],
        ["docker", "run", "--rm", image, "info"],
        ["docker", "run", "--rm", "--entrypoint", "python", image, "healthcheck.py"],
    ]


def run_checks(root, image, runner=subprocess.run):
    for command in commands(image):
        result = runner(command, cwd=root, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(
                f"command failed ({result.returncode}): {' '.join(command)}\n"
                f"{result.stdout.strip()}\n{result.stderr.strip()}"
            )
    return {"status": "passed", "image": image, "checks": len(commands(image))}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a scaffolded workflow in Docker")
    parser.add_argument("--image", default="codexwright-generated-check")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="codexwright-docker-") as tmp:
        root = Path(tmp)
        scaffold(root, fixture_spec())
        result = run_checks(root, args.image)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps({"status": "failed", "error": str(error)}))
        raise SystemExit(1)
