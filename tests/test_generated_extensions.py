import asyncio
import json
import sys

import pytest

import codexwright
from codexwright.extensions import default_manifest
from codexwright.target import scaffold
from test_generated_eval import FakeCodex, load


@pytest.fixture
def generated(tmp_path, spec, monkeypatch):
    root = tmp_path / "generated"
    root.mkdir()
    scaffold(root, spec)
    module = load(root)
    monkeypatch.setattr(module, "AsyncCodex", FakeCodex)
    FakeCodex.starts, FakeCodex.responses = [], {}
    return module


def write_extensions(module, metrics):
    path = module.ROOT / "workflow.extensions.json"
    path.write_text(json.dumps({**default_manifest(), "eval_metrics": metrics}), encoding="utf-8")


def write_metrics(module, function):
    (module.ROOT / "metrics.py").write_text(function, encoding="utf-8")


def run_main(module, monkeypatch, capsys, argv):
    monkeypatch.setattr(sys, "argv", ["run_workflow.py", *argv])
    code = module.main()
    return code, json.loads(capsys.readouterr().out)


def test_scaffold_writes_build_and_extension_metadata(generated):
    build = json.loads((generated.ROOT / "workflow.build.json").read_text())
    assert build["schema_version"] == "1.0"
    assert build["builder"] == "codexwright"
    assert build["builder_version"] == codexwright.__version__
    assert build["spec_schema_version"] == "1.0"
    assert build["created_at"].endswith("Z")
    assert json.loads((generated.ROOT / "workflow.extensions.json").read_text()) == default_manifest()


def test_scaffold_readme_lists_eval_and_observe_operations(generated):
    text = (generated.ROOT / "README.md").read_text(encoding="utf-8")
    for operation in ("eval", "compare", "analyze", "info", "trace", "cost"):
        assert f"`{operation}`" in text, operation


def test_info_reports_versions_runtime_and_extensions(generated, monkeypatch, capsys):
    code, report = run_main(generated, monkeypatch, capsys, ["info"])
    assert code == 0
    assert report["builder"] == "codexwright"
    assert report["builder_version"] == codexwright.__version__
    assert report["spec_schema_version"] == "1.0"
    assert report["runtime_target"] == "codex_sdk"
    assert report["version_negotiation"] == "compatible"
    assert report["extensions"] == {"status": "declared", "target_runtime": "codex_sdk", "deploy_targets": [], "eval_metrics": []}


def test_incompatible_spec_schema_refuses_to_run(generated):
    path = generated.ROOT / "workflow.build.json"
    build = json.loads(path.read_text())
    build["spec_schema_version"] = "2.0"
    path.write_text(json.dumps(build))
    with pytest.raises(ValueError, match="Incompatible spec schema version 2.0"):
        asyncio.run(generated.run({"value": "hello"}))


def test_invalid_target_runtime_refuses_to_run(generated):
    path = generated.ROOT / "workflow.extensions.json"
    path.write_text(json.dumps({**default_manifest(), "target_runtime": {"name": "other"}}), encoding="utf-8")
    with pytest.raises(ValueError, match="target_runtime must be codex_sdk"):
        asyncio.run(generated.run({"value": "hello"}))


def test_info_flags_incompatible_build(generated, monkeypatch, capsys):
    path = generated.ROOT / "workflow.build.json"
    build = json.loads(path.read_text())
    build["spec_schema_version"] = "2.0"
    path.write_text(json.dumps(build))
    code, report = run_main(generated, monkeypatch, capsys, ["info"])
    assert code == 1
    assert report["version_negotiation"] == "incompatible"
    assert "Incompatible" in report["error"]


def test_missing_build_metadata_is_legacy_not_upgraded(generated, tmp_path, capsys):
    (generated.ROOT / "workflow.build.json").unlink()
    result = asyncio.run(generated.run({"value": "hello"}, state_path=tmp_path / "state/latest.json"))
    assert result["status"] == "passed"
    assert "legacy" in capsys.readouterr().err
    assert not (generated.ROOT / "workflow.build.json").exists()
    assert generated.build_metadata() is None


def test_custom_metric_pass_and_fail_via_eval_cli(generated, tmp_path, monkeypatch, capsys):
    write_metrics(generated, "def long_enough(case, output, state):\n    ok = len(case['input']['value']) >= 3\n    return {'passed': ok, 'score': 1.0 if ok else 0.0, 'reason': None if ok else 'too short'}\n")
    write_extensions(generated, [{"name": "long_enough", "description": "Inputs need three characters", "entrypoint": "metrics:long_enough"}])
    dataset = tmp_path / "dataset.json"
    dataset.write_text(json.dumps({"schema_version": "1.0", "name": "metrics", "cases": [{"id": "long", "input": {"value": "hello"}}, {"id": "short", "input": {"value": "x"}}]}))
    report_path = tmp_path / "report.json"
    code, _ = run_main(generated, monkeypatch, capsys, ["eval", "--dataset", str(dataset), "--state-dir", str(tmp_path / "state"), "--report", str(report_path), "--metric", "long_enough", "--min-pass-rate", "1.0"])
    assert code == 1
    report = json.loads(report_path.read_text())
    assert report["metrics"] == ["long_enough"]
    by_id = {item["id"]: item for item in report["cases"]}
    assert by_id["long"]["status"] == "passed"
    assert by_id["long"]["metrics"]["long_enough"] == {"passed": True, "score": 1.0, "reason": None}
    assert by_id["short"]["status"] == "failed"
    assert by_id["short"]["error"] == "Metric failed: long_enough: too short"
    assert by_id["short"]["metrics"]["long_enough"]["passed"] is False


def test_missing_metric_is_a_dataset_failure(generated, tmp_path):
    dataset = {"schema_version": "1.0", "name": "metrics", "cases": [{"id": "one", "input": {"value": "hello"}}]}
    with pytest.raises(ValueError, match="Unknown eval metric: absent .*none"):
        asyncio.run(generated.eval_dataset(dataset, state_dir=tmp_path / "state", metrics=["absent"]))


def test_metric_outside_project_root_is_rejected(generated, tmp_path):
    write_extensions(generated, [{"name": "outside", "description": "Escapes root", "entrypoint": "../../outside:check"}])
    dataset = {"schema_version": "1.0", "name": "metrics", "cases": [{"id": "one", "input": {"value": "hello"}}]}
    with pytest.raises(ValueError, match="module:function"):
        asyncio.run(generated.eval_dataset(dataset, state_dir=tmp_path / "state", metrics=["outside"]))


def test_analyze_clusters_failures_deterministically(generated, tmp_path, monkeypatch, capsys):
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps({"schema_version": "1.0", "cases": [
        {"id": "a", "status": "failed", "error": "Timeout after 3.2s for run 12345"},
        {"id": "b", "status": "failed", "error": "Timeout after 7s for run 999"},
        {"id": "c", "status": "error", "error": "boom 0xdeadbeef"},
        {"id": "d", "status": "passed", "error": None},
    ]}))
    code, analysis = run_main(generated, monkeypatch, capsys, ["analyze", "--report", str(report_path)])
    assert code == 0
    assert analysis["schema_version"] == "1.0"
    assert analysis["summary"] == {"total_cases": 4, "failed": 2, "errors": 1, "clusters": 2}
    assert analysis["clusters"] == [
        {"key": "error: boom <id>", "count": 1, "cases": ["c"]},
        {"key": "failed: Timeout after <n>s for run <n>", "count": 2, "cases": ["a", "b"]},
    ]


def test_analyze_rejects_malformed_report(generated, monkeypatch, capsys):
    code, result = run_main(generated, monkeypatch, capsys, ["analyze", "--report", "/nonexistent/report.json"])
    assert code == 1 and result["status"] == "failed"


def test_analyze_rejects_report_without_cases(generated, tmp_path, monkeypatch, capsys):
    path = tmp_path / "report.json"
    path.write_text(json.dumps({"schema_version": "1.0"}))
    code, result = run_main(generated, monkeypatch, capsys, ["analyze", "--report", str(path)])
    assert code == 1 and "cases" in result["error"]
