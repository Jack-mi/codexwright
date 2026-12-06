import asyncio
import copy
import json
from types import SimpleNamespace

import pytest

from codexwright.contracts import ArchitectureSpec
from codexwright.errors import CodexwrightError
from codexwright.service import BuildService
from codexwright.verify import verify_project
from test_service import FakeRuntime


def declared(name, applies, trigger="a fact that makes the class applicable", probe="how the class is probed"):
    return {"name": name, "applies": applies, "trigger": trigger, "probe": probe}


def spec_with_classes(spec_dict, classes):
    data = copy.deepcopy(spec_dict)
    data["verification"]["adversarial_classes"] = classes
    return ArchitectureSpec.model_validate(data)


def test_unknown_duplicate_and_incomplete_class_declarations_are_rejected(spec_dict):
    with pytest.raises(ValueError):
        ArchitectureSpec.model_validate({**copy.deepcopy(spec_dict), "verification": {**spec_dict["verification"], "adversarial_classes": [declared("not_a_class", True)]}})
    with pytest.raises(ValueError, match="Duplicate adversarial class"):
        spec_with_classes(spec_dict, [declared("stale_state", True), declared("stale_state", False)])
    with pytest.raises(ValueError):
        spec_with_classes(spec_dict, [{"name": "stale_state", "applies": True, "trigger": "", "probe": "probe"}])
    with pytest.raises(ValueError):
        spec_with_classes(spec_dict, [{"name": "stale_state", "applies": False, "trigger": "trigger", "probe": ""}])


def test_verification_report_declares_every_class(tmp_path, spec_dict):
    spec = spec_with_classes(spec_dict, [declared("stale_state", True), declared("flaky_test", False, probe="no new timing-sensitive test exists")])
    root = tmp_path / "target"; root.mkdir()
    (root / "run_workflow.py").write_text("value = 'fixture'\n")
    report = verify_project(spec, root, tmp_path / "evidence")
    names = {item["name"]: item for item in report["adversarial_classes"]}
    assert set(names) == {"stale_state", "flaky_test"}
    assert names["stale_state"]["status"] == "declared" and names["flaky_test"]["applies"] is False


def review(service, spec, candidate, report, verdict):
    class ReviewRuntime(FakeRuntime):
        async def run(self, thread, text, **kwargs):
            result = await super().run(thread, text, **kwargs)
            return SimpleNamespace(id="turn_review", final_response=result.final_response)

    service.runtime_factory = ReviewRuntime
    ReviewRuntime.response = verdict
    return asyncio.run(service.independent_review(spec, candidate, report, "run_review"))


def base_verdict(classes):
    return {"verdict": "passed", "covered_checks": ["artifact"], "evidence": ["receipt"], "unresolved": [], "adversarial_classes": classes}


def test_independent_review_requires_complete_adversarial_coverage(tmp_path, spec_dict):
    spec = spec_with_classes(spec_dict, [declared("stale_state", True), declared("flaky_test", False, probe="no new timing-sensitive test exists")])
    service = BuildService(tmp_path / "state", runtime_factory=FakeRuntime)
    candidate = tmp_path / "candidate"; candidate.mkdir()
    (candidate / "run_workflow.py").write_text("value = 'fixture'\n")
    report = {"status": "passed", "checks": [{"id": "artifact", "kind": "artifact", "required": True, "status": "passed"}]}
    good = review(service, spec, candidate, report, base_verdict([
        {"name": "stale_state", "status": "probed", "evidence": "re-ran verify after mutation"},
        {"name": "flaky_test", "status": "not_applicable", "reason": "no new timing-sensitive test exists"},
    ]))
    assert good["semantic_review"]["verdict"] == "passed"
    for verdict, message in (
        (base_verdict([{"name": "stale_state", "status": "probed", "evidence": "receipt"}]), "cover every declared"),
        (base_verdict([{"name": "stale_state", "status": "probed", "evidence": "receipt"}, {"name": "flaky_test", "status": "probed", "evidence": "receipt"}]), "non-applicable adversarial class"),
        (base_verdict([{"name": "stale_state", "status": "not_applicable", "reason": "skipped"}, {"name": "flaky_test", "status": "not_applicable", "reason": "none"}]), "not probed"),
        (base_verdict([{"name": "stale_state", "status": "probed", "evidence": "receipt"}, {"name": "flaky_test", "status": "not_applicable", "reason": "none"}, {"name": "hung_command", "status": "probed", "evidence": "receipt"}]), "unknown or duplicate"),
    ):
        with pytest.raises(CodexwrightError, match=message) as error:
            review(service, spec, candidate, report, verdict)
        assert error.value.code == "semantic_review_failed"
