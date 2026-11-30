import json

import pytest

from codexwright.extensions import (
    default_manifest,
    load_manifest,
    load_metric,
    manifest_path,
    summary,
    validate_manifest,
)


def metric_manifest(entrypoint, name="accuracy"):
    return {**default_manifest(), "eval_metrics": [{"name": name, "description": "Custom metric", "entrypoint": entrypoint}]}


def write_manifest(root, value):
    manifest_path(root).write_text(json.dumps(value), encoding="utf-8")


def test_default_manifest_is_valid_and_summarized():
    manifest = validate_manifest(default_manifest())
    assert summary(manifest) == {"target_runtime": "codex_sdk", "deploy_targets": [], "eval_metrics": []}


def test_missing_manifest_is_empty_extensions(tmp_path):
    assert load_manifest(tmp_path) == default_manifest()


@pytest.mark.parametrize("runtime", [{"name": "openai_agents"}, {"name": "codex_cli"}, {}])
def test_target_runtime_is_bounded_to_codex_sdk(runtime):
    value = {**default_manifest(), "target_runtime": runtime}
    with pytest.raises(ValueError, match="target_runtime"):
        validate_manifest(value)


def test_unknown_keys_and_schema_versions_are_rejected():
    with pytest.raises(ValueError, match="unknown keys"):
        validate_manifest({**default_manifest(), "extra": True})
    with pytest.raises(ValueError, match="schema_version"):
        validate_manifest({**default_manifest(), "schema_version": "2.0"})
    metric = {"name": "m", "description": "d", "entrypoint": "metrics:check", "timeout": 3}
    with pytest.raises(ValueError, match="unknown keys"):
        validate_manifest({**default_manifest(), "eval_metrics": [metric]})


def test_deploy_targets_are_declarations_with_safe_entrypoints():
    value = {**default_manifest(), "deploy_targets": [{"name": "docker", "description": "Container image", "entrypoint": "deploy/Dockerfile"}]}
    assert summary(validate_manifest(value))["deploy_targets"] == ["docker"]
    for entrypoint in ("/etc/passwd", "../outside.sh"):
        item = {"name": "docker", "description": "Container image", "entrypoint": entrypoint}
        with pytest.raises(ValueError, match="relative path"):
            validate_manifest({**default_manifest(), "deploy_targets": [item]})


@pytest.mark.parametrize("entrypoint", ["/abs/metrics:check", "../outside:check", "pkg/../metrics:check", "metrics", "metrics:", ":check"])
def test_metric_entrypoints_stay_relative(entrypoint):
    with pytest.raises(ValueError, match="module:function"):
        validate_manifest(metric_manifest(entrypoint))


def test_metric_requires_entrypoint():
    item = {"name": "accuracy", "description": "Custom metric"}
    with pytest.raises(ValueError, match="requires an entrypoint"):
        validate_manifest({**default_manifest(), "eval_metrics": [item]})


def test_load_metric_imports_project_local_function(tmp_path):
    (tmp_path / "metrics.py").write_text("def accuracy(case, output, state):\n    return output == case['input']\n", encoding="utf-8")
    write_manifest(tmp_path, metric_manifest("metrics:accuracy"))
    function = load_metric(tmp_path, "accuracy")
    assert function({"input": "x"}, "x", {}) is True


def test_unknown_metric_lists_declared_names(tmp_path):
    (tmp_path / "metrics.py").write_text("def accuracy(case, output, state):\n    return True\n", encoding="utf-8")
    write_manifest(tmp_path, metric_manifest("metrics:accuracy"))
    with pytest.raises(ValueError, match="Unknown eval metric: other .*accuracy"):
        load_metric(tmp_path, "other")


def test_wrong_signature_and_missing_function_are_rejected(tmp_path):
    (tmp_path / "metrics.py").write_text("def two(case, output):\n    return True\n\ndef three(case, output, state):\n    return True\n", encoding="utf-8")
    write_manifest(tmp_path, metric_manifest("metrics:two"))
    with pytest.raises(ValueError, match="case, output, state"):
        load_metric(tmp_path, "accuracy")
    write_manifest(tmp_path, metric_manifest("metrics:absent"))
    with pytest.raises(ValueError, match="Metric function not found"):
        load_metric(tmp_path, "accuracy")


def test_missing_module_and_import_errors_are_clear(tmp_path):
    write_manifest(tmp_path, metric_manifest("missing.module:check"))
    with pytest.raises(ValueError, match="Metric module not found"):
        load_metric(tmp_path, "accuracy")
    (tmp_path / "broken.py").write_text("raise RuntimeError('boom')\n", encoding="utf-8")
    write_manifest(tmp_path, metric_manifest("broken:check"))
    with pytest.raises(ValueError, match="failed to import: RuntimeError: boom"):
        load_metric(tmp_path, "accuracy")


def test_symlinked_metric_module_is_rejected(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("def check(case, output, state):\n    return True\n", encoding="utf-8")
    (root / "metrics.py").symlink_to(outside)
    write_manifest(root, metric_manifest("metrics:check"))
    with pytest.raises(ValueError, match="symlink"):
        load_metric(root, "accuracy")


def test_symlinked_manifest_is_rejected(tmp_path):
    outside = tmp_path / "manifest.json"
    outside.write_text(json.dumps(default_manifest()), encoding="utf-8")
    manifest_path(tmp_path).symlink_to(outside)
    with pytest.raises(ValueError, match="symlink"):
        load_manifest(tmp_path)
