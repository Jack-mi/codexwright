import asyncio

import pytest

from codexwright.contracts import ArchitectureSpec
from codexwright.errors import CodexwrightError
from codexwright.service import BuildService


class CatalogRuntime:
    def __init__(self, models):
        self.models = models

    async def model_catalog(self, cwd):
        return sorted(self.models)


class ExplodingRuntime:
    async def model_catalog(self, cwd):
        raise AssertionError("The catalog must not be read without declared models")


def spec_with_model(spec, model):
    data = spec.model_dump(mode="json")
    data["agents"][0]["model"] = model
    return ArchitectureSpec.model_validate(data)


def test_declared_models_must_exist_in_the_runtime_catalog(tmp_path, spec):
    service = BuildService(tmp_path / "state")
    with pytest.raises(CodexwrightError, match="not available in the runtime catalog") as error:
        asyncio.run(service.check_declared_models(spec_with_model(spec, "missing-model"), "run_x", tmp_path, CatalogRuntime(["other-model"])))
    assert error.value.code == "model_unavailable"
    assert error.value.details["missing"] == ["missing-model"] and error.value.details["available"] == ["other-model"]
    asyncio.run(service.check_declared_models(spec_with_model(spec, "other-model"), "run_x", tmp_path, CatalogRuntime(["other-model"])))


def test_a_spec_without_declared_models_never_reads_the_catalog(tmp_path, spec):
    service = BuildService(tmp_path / "state")
    asyncio.run(service.check_declared_models(spec, "run_x", tmp_path, ExplodingRuntime()))
