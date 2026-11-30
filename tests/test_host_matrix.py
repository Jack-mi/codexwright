import asyncio
import importlib.util
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("host_matrix", ROOT / "scripts" / "host_matrix.py")
host_matrix = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(host_matrix)


def test_adapter_configs_agree_on_the_same_mcp():
    host_matrix.check_configs(host_matrix.configs())


def test_mismatched_apply_exposure_is_rejected():
    value = host_matrix.configs()
    value["opencode"]["env"] = {}
    with pytest.raises(ValueError, match="approval-gated"):
        host_matrix.check_configs(value)


def test_one_host_stdio_handshake_and_registration():
    with tempfile.TemporaryDirectory(prefix="codexwright-host-") as home:
        row = asyncio.run(
            host_matrix.probe(
                "codex",
                command=sys.executable,
                args=["-m", "codexwright.mcp_server"],
                env={"CODEXWRIGHT_HOME": home},
            )
        )
    assert row["server"] == "codexwright"
    assert row["tools"] == 10
    assert row["workspace"].startswith("ws_")
