import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_harness():
    spec = importlib.util.spec_from_file_location("edit_regression", ROOT / "scripts" / "edit_regression.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_static_run_writes_json_report(tmp_path):
    output = tmp_path / "report.json"
    code = load_harness().main(["--mode", "static", "--case", "empty-proposal", "--output", str(output)])
    assert code == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["schema_version"] == "1.0"
    assert report["mode"] == "static"
    assert report["summary"] == {"total": 1, "passed": 1, "failed": 0}
    assert report["cases"][0]["name"] == "empty-proposal"


def test_case_exception_is_recorded_as_failure(tmp_path, monkeypatch):
    module = load_harness()

    def fail(*args, **kwargs):
        raise RuntimeError("runtime unavailable")

    monkeypatch.setattr(module, "run_case", fail)
    output = tmp_path / "report.json"
    code = module.main(["--mode", "static", "--case", "empty-proposal", "--output", str(output)])
    assert code == 1
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["summary"] == {"total": 1, "passed": 0, "failed": 1}
    assert "RuntimeError: runtime unavailable" in report["cases"][0]["observed"]


def test_quota_error_stops_remaining_cases(tmp_path, monkeypatch):
    module = load_harness()
    calls = []

    def fail(case, **kwargs):
        calls.append(case["name"])
        raise RuntimeError("insufficient_quota")

    monkeypatch.setattr(module, "run_case", fail)
    output = tmp_path / "report.json"
    code = module.main([
        "--mode", "static",
        "--case", "empty-proposal",
        "--case", "docs-only-change",
        "--output", str(output),
    ])
    assert code == 1
    assert calls == ["docs-only-change"]
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["summary"] == {"total": 1, "passed": 0, "failed": 1, "stopped": "quota_exhausted"}
