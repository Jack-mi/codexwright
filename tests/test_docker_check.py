import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load_script():
    spec = importlib.util.spec_from_file_location("docker_check", ROOT / "scripts" / "docker_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_run_checks_uses_build_info_and_healthcheck(tmp_path):
    calls = []

    def runner(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    result = load_script().run_checks(tmp_path, "example-image", runner=runner)
    assert result == {"status": "passed", "image": "example-image", "checks": 4}
    assert calls == [
        ["docker", "build", "-t", "example-image", "."],
        ["docker", "run", "--rm", "example-image", "--help"],
        ["docker", "run", "--rm", "example-image", "info"],
        ["docker", "run", "--rm", "--entrypoint", "python", "example-image", "healthcheck.py"],
    ]


def test_run_checks_fails_on_nonzero_exit(tmp_path):
    def runner(command, **kwargs):
        return SimpleNamespace(returncode=1, stdout="", stderr="boom")

    with pytest.raises(RuntimeError, match="boom"):
        load_script().run_checks(tmp_path, "example-image", runner=runner)
