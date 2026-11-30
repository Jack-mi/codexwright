import copy
import subprocess
import sys

from codexwright.contracts import ArchitectureSpec
from codexwright.target import scaffold


def test_scaffold_writes_deployment_files(tmp_path, spec):
    root = tmp_path / "generated"
    root.mkdir()
    scaffold(root, spec)
    for name in ("Dockerfile", ".dockerignore", "healthcheck.py", ".github/workflows/ci.yml"):
        assert (root / name).is_file(), name


def test_healthcheck_passes_in_generated_root(tmp_path, spec):
    root = tmp_path / "generated"
    root.mkdir()
    scaffold(root, spec)
    result = subprocess.run([sys.executable, "healthcheck.py"], cwd=root, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"


def test_deploy_files_reference_healthcheck_ci_and_eval(tmp_path, spec):
    root = tmp_path / "generated"
    root.mkdir()
    scaffold(root, spec)
    assert "healthcheck.py" in (root / "Dockerfile").read_text()
    ci = (root / ".github/workflows/ci.yml").read_text()
    assert "mas eval" in ci
    assert "pytest" in ci
    assert "python healthcheck.py" in ci
    assert ".workflow-runs" in (root / ".dockerignore").read_text()


def test_narrow_write_roots_still_filter_deploy_files(tmp_path, spec_dict):
    # Deployment files are scaffold output and follow write_roots, not a special
    # case: a spec scoped to app/ matches no root-level generated file.
    data = copy.deepcopy(spec_dict)
    data["controls"]["write_roots"] = ["app"]
    root = tmp_path / "generated"
    root.mkdir()
    files = scaffold(root, ArchitectureSpec.model_validate(data))
    assert files == {}
    assert "Dockerfile" not in files
    assert not (root / "Dockerfile").exists()
    assert not (root / ".github").exists()
    assert not (root / "healthcheck.py").exists()


def test_write_roots_can_limit_to_specific_deploy_files(tmp_path, spec_dict):
    data = copy.deepcopy(spec_dict)
    data["controls"]["write_roots"] = ["Dockerfile", "healthcheck.py"]
    root = tmp_path / "generated"
    root.mkdir()
    scaffold(root, ArchitectureSpec.model_validate(data))
    assert sorted(path.name for path in root.iterdir()) == ["Dockerfile", "healthcheck.py"]
