import asyncio
import hashlib
import importlib.util
import json
import sys
from types import SimpleNamespace

import pytest

from codexwright.target import scaffold


def load(root):
    module_spec = importlib.util.spec_from_file_location("generated_eval_fixture", root / "run_workflow.py")
    module = importlib.util.module_from_spec(module_spec)
    sys.modules.pop("execution", None)
    sys.path.insert(0, str(root))
    try:
        module_spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def usage():
    return SimpleNamespace(total=SimpleNamespace(total_tokens=100), last=SimpleNamespace(total_tokens=100, input_tokens=60, output_tokens=40))


class FakeCodex:
    starts = []
    responses = {}

    def __init__(self, config=None):
        self.config = config

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def thread_start(self, **kwargs):
        self.starts.append(kwargs)
        return FakeThread(f"thread_{len(self.starts)}")

    async def thread_resume(self, thread_id, **kwargs):
        return FakeThread(thread_id)


class FakeThread:
    def __init__(self, name):
        self.id = name

    async def turn(self, value, **kwargs):
        schema = kwargs.get("output_schema")
        input_value = None
        if isinstance(value, str):
            try:
                parsed = json.loads(value.split("\n", 1)[0])
                input_value = parsed.get("value") if isinstance(parsed, dict) else None
            except ValueError:
                pass

        class Handle:
            id = "turn_fixture"

            async def run(self):
                await asyncio.sleep(0.005)
                response = FakeCodex.responses.get(input_value, "OK")
                final = json.dumps({"value": response}) if schema else "READY"
                return SimpleNamespace(id=self.id, status="completed", error=None, final_response=final, usage=usage(), items=[])

            async def interrupt(self):
                pass

        return Handle()


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def dataset(*cases):
    return {"schema_version": "1.0", "name": "smoke", "cases": list(cases)}


def case(case_id, value, expected="OK"):
    return {"id": case_id, "input": {"value": value}, "assertions": [{"field": "value", "operator": "equals", "value": expected}]}


@pytest.fixture
def generated(tmp_path, spec, monkeypatch):
    root = tmp_path / "generated"
    root.mkdir()
    scaffold(root, spec)
    module = load(root)
    monkeypatch.setattr(module, "AsyncCodex", FakeCodex)
    FakeCodex.starts, FakeCodex.responses = [], {}
    return module


def test_eval_dataset_passes_and_writes_report(generated, tmp_path):
    report_path = tmp_path / "report.json"
    data = dataset(case("case-a", "good"), case("case-b", "great"))
    report = asyncio.run(generated.eval_dataset(data, state_dir=tmp_path / "state", report_path=report_path))
    assert report["status"] == "passed"
    assert report["summary"] == {"total": 2, "passed": 2, "failed": 0, "errors": 0, "pass_rate": 1.0}
    assert [item["status"] for item in report["cases"]] == ["passed", "passed"]
    assert report["spec_revision"] == generated.SPEC["revision"]
    assert report["spec_sha256"] == canonical(generated.SPEC)
    assert report["dataset_sha256"] == canonical(data)
    assert report["eval_run"]
    assert json.loads(report_path.read_text()) == report
    assert list((tmp_path / "state" / "eval").rglob("case-a.json"))
    assert list((tmp_path / "state" / "eval").rglob("case-b.json"))


def test_failed_assertion_sets_pass_rate_zero(generated, tmp_path):
    report = asyncio.run(generated.eval_dataset(dataset(case("bad", "good", "NOPE")), state_dir=tmp_path / "state", report_path=tmp_path / "report.json"))
    assert report["status"] == "failed"
    assert report["summary"] == {"total": 1, "passed": 0, "failed": 1, "errors": 0, "pass_rate": 0.0}
    assert report["cases"][0]["status"] == "failed"
    assert "acceptance failed" in report["cases"][0]["error"]


def test_invalid_dataset_assertion_is_rejected_before_running(generated, tmp_path):
    data = dataset({"id": "bad", "input": {"value": "good"}, "assertions": [{"field": "value", "operator": "unknown"}]})
    with pytest.raises(ValueError, match="operator"):
        asyncio.run(generated.eval_dataset(data, state_dir=tmp_path / "state", report_path=tmp_path / "report.json"))
    assert not (tmp_path / "state").exists()


def test_min_pass_rate_threshold_via_cli(generated, tmp_path, monkeypatch, capsys):
    FakeCodex.responses = {"good": "OK", "bad": "BAD"}
    data = dataset(case("good", "good"), case("bad", "bad"))
    dataset_path = tmp_path / "dataset.json"
    dataset_path.write_text(json.dumps(data))
    monkeypatch.setattr(sys, "argv", ["run_workflow.py", "eval", "--dataset", str(dataset_path), "--state-dir", str(tmp_path / "state"), "--report", str(tmp_path / "report.json"), "--min-pass-rate", "0.6"])
    assert generated.main() == 1
    assert json.loads(capsys.readouterr().out)["summary"]["pass_rate"] == 0.5
    monkeypatch.setattr(sys, "argv", ["run_workflow.py", "eval", "--dataset", str(dataset_path), "--state-dir", str(tmp_path / "state"), "--report", str(tmp_path / "report-2.json"), "--min-pass-rate", "0.5"])
    assert generated.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "passed"


def report(spec_sha, cases):
    return {"schema_version": "1.0", "spec_sha256": spec_sha, "cases": cases}


def test_compare_reports_detects_improvement_and_regression(generated):
    improved = generated.compare_reports(generated_report("a", "failed"), generated_report("a", "passed"))
    assert improved["status"] == "passed" and improved["improved"] == ["a"]
    assert improved["cases"]["a"]["status"] == "improved"
    regressed = generated.compare_reports(generated_report("a", "passed"), generated_report("a", "failed"))
    assert regressed["status"] == "regressed" and regressed["regressed"] == ["a"]
    new_failing = generated.compare_reports(report("a", []), report("a", [{"id": "b", "status": "failed"}]))
    assert new_failing["status"] == "regressed" and new_failing["new"] == ["b"] and new_failing["regressed"] == ["b"]


def test_compare_reports_is_not_comparable_across_spec_hashes(generated, tmp_path, monkeypatch, capsys):
    old_path, new_path = tmp_path / "old.json", tmp_path / "new.json"
    old_path.write_text(json.dumps(report("a", [{"id": "case", "status": "passed"}])))
    new_path.write_text(json.dumps(report("b", [{"id": "case", "status": "passed"}])))
    comparison = generated.compare_reports(json.loads(old_path.read_text()), json.loads(new_path.read_text()))
    assert comparison["status"] == "not_comparable" and comparison["spec_changed"] is True
    monkeypatch.setattr(sys, "argv", ["run_workflow.py", "compare", "--old", str(old_path), "--new", str(new_path)])
    assert generated.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "not_comparable"


def generated_report(case_id, status):
    return report("spec", [{"id": case_id, "status": status}])
