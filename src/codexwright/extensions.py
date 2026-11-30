"""Bounded extension manifest for generated Codex SDK workflow projects.

The manifest only declares what a project may expose outside its workflow code.
Eval metrics are project-local ``module:function`` hooks; deploy targets are
declarations with no execution in this change.
"""

import hashlib
import importlib.util
import inspect
import json
import re
import sys
from pathlib import Path

MANIFEST_NAME = "workflow.extensions.json"
SCHEMA_VERSION = "1.0"
TARGET_RUNTIME = "codex_sdk"
TOP_LEVEL_KEYS = {"schema_version", "target_runtime", "deploy_targets", "eval_metrics"}
DEPLOY_KEYS = {"name", "description", "entrypoint"}
METRIC_KEYS = {"name", "description", "entrypoint"}
NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
MODULE_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")
FUNCTION_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def manifest_path(root):
    return Path(root).resolve() / MANIFEST_NAME


def default_manifest():
    return {"schema_version": SCHEMA_VERSION, "target_runtime": {"name": TARGET_RUNTIME}, "deploy_targets": [], "eval_metrics": []}


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(label + " must be a non-empty string")
    return value


def _name(value, label):
    if not isinstance(value, str) or not NAME_PATTERN.fullmatch(value):
        raise ValueError(label + " must be a short identifier")
    return value


def _relative_path(value, label):
    _text(value, label)
    if value.startswith(("/", "\\")) or ".." in Path(value).parts:
        raise ValueError(label + " must be a safe relative path")
    return value


def symbol(entrypoint):
    """Split and validate a ``module:function`` entrypoint."""
    module, separator, function = str(entrypoint).partition(":")
    if not separator or not MODULE_PATTERN.fullmatch(module) or not FUNCTION_PATTERN.fullmatch(function):
        raise ValueError("Entrypoint must be a relative module:function: " + str(entrypoint))
    return module, function


def accepts_case_output_state(function):
    try:
        parameters = list(inspect.signature(function).parameters.values())
    except (TypeError, ValueError):
        return False
    if any(parameter.kind == parameter.VAR_POSITIONAL for parameter in parameters):
        return True
    positional = [parameter for parameter in parameters if parameter.kind in (parameter.POSITIONAL_ONLY, parameter.POSITIONAL_OR_KEYWORD)]
    return len(positional) >= 3


def _declared(items, label, keys, check):
    if not isinstance(items, list):
        raise ValueError(label + "s must be a list")
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError(label + " entries must be objects")
        unknown = set(item) - keys
        if unknown:
            raise ValueError(label + " entry has unknown keys: " + ", ".join(sorted(unknown)))
        name = _name(item.get("name"), label + " name")
        if name in seen:
            raise ValueError("Duplicate " + label + " name: " + name)
        seen.add(name)
        _text(item.get("description"), label + " " + name + " description")
        if "entrypoint" in item:
            check(item["entrypoint"], label + " " + name + " entrypoint")
    return items


def validate_manifest(value):
    if not isinstance(value, dict):
        raise ValueError("Extension manifest must be an object")
    unknown = set(value) - TOP_LEVEL_KEYS
    if unknown:
        raise ValueError("Extension manifest has unknown keys: " + ", ".join(sorted(unknown)))
    if value.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Extension manifest schema_version must be " + SCHEMA_VERSION)
    runtime = value.get("target_runtime")
    if not isinstance(runtime, dict) or set(runtime) != {"name"}:
        raise ValueError("target_runtime must be an object with only a name")
    if runtime["name"] != TARGET_RUNTIME:
        raise ValueError("target_runtime must be " + TARGET_RUNTIME + "; got " + str(runtime["name"]))
    _declared(value.get("deploy_targets"), "deploy target", DEPLOY_KEYS, _relative_path)
    _declared(value.get("eval_metrics"), "eval metric", METRIC_KEYS, lambda entrypoint, label: symbol(entrypoint))
    for item in value.get("eval_metrics") or []:
        if "entrypoint" not in item:
            raise ValueError("Eval metric " + item["name"] + " requires an entrypoint")
    return value


def load_manifest(root):
    path = manifest_path(root)
    if path.is_symlink():
        raise ValueError(MANIFEST_NAME + " must not be a symlink")
    if not path.is_file():
        return default_manifest()
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid extension manifest JSON: " + str(path)) from exc
    return validate_manifest(value)


def metric_file(root, module):
    root = Path(root).resolve()
    base = root.joinpath(*module.split("."))
    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
        if candidate.exists() or candidate.is_symlink():
            current = root
            for part in candidate.relative_to(root).parts:
                current = current / part
                if current.is_symlink():
                    raise ValueError("Metric module must not use symlinks: " + module)
            if not candidate.resolve().is_relative_to(root) or not candidate.is_relative_to(root):
                raise ValueError("Metric module escapes the project root: " + module)
            if not candidate.is_file():
                raise ValueError("Metric module not found: " + module)
            return candidate
    raise ValueError("Metric module not found: " + module)


def load_metric(root, name, manifest=None):
    root = Path(root).resolve()
    manifest = load_manifest(root) if manifest is None else manifest
    entry = next((item for item in manifest["eval_metrics"] if item["name"] == name), None)
    if entry is None:
        declared = ", ".join(item["name"] for item in manifest["eval_metrics"]) or "none"
        raise ValueError("Unknown eval metric: " + name + " (declared: " + declared + ")")
    module_name, function_name = symbol(entry.get("entrypoint"))
    path = metric_file(root, module_name)
    unique = "workflow_metric_" + hashlib.sha256(str(path).encode()).hexdigest()[:12]
    spec = importlib.util.spec_from_file_location(unique, path)
    if spec is None or spec.loader is None:
        raise ValueError("Cannot import metric module: " + module_name)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(root))
    try:
        sys.modules[unique] = module
        spec.loader.exec_module(module)
    except Exception as exc:
        sys.modules.pop(unique, None)
        raise ValueError("Metric module " + module_name + " failed to import: " + type(exc).__name__ + ": " + str(exc)) from exc
    finally:
        sys.path.remove(str(root))
    function = getattr(module, function_name, None)
    if not callable(function):
        raise ValueError("Metric function not found: " + entry["entrypoint"])
    if not accepts_case_output_state(function):
        raise ValueError("Metric " + name + " must accept (case, output, state)")
    return function


def summary(manifest):
    return {
        "target_runtime": manifest["target_runtime"]["name"],
        "deploy_targets": [item["name"] for item in manifest["deploy_targets"]],
        "eval_metrics": [item["name"] for item in manifest["eval_metrics"]],
    }
