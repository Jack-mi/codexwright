#!/usr/bin/env python3
"""Verify an installed wheel without importing the source checkout."""

import asyncio
import importlib.metadata
import importlib.resources
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

EXPECTED = {
    "codexwright_preflight",
    "codexwright_register",
    "codexwright_import",
    "codexwright_login",
    "codexwright_recover",
    "codexwright_invoke",
    "codexwright_verify",
    "codexwright_status",
    "codexwright_read",
    "codexwright_apply",
}


async def probe(home):
    environment = {**os.environ, "CODEXWRIGHT_HOME": home, "CODEXWRIGHT_ALLOW_APPLY": "1"}
    parameters = StdioServerParameters(command=sys.executable, args=["-m", "codexwright.mcp_server"], env=environment)
    async with stdio_client(parameters) as (read, write):
        async with ClientSession(read, write) as client:
            initialized = await client.initialize()
            tools = {item.name for item in (await client.list_tools()).tools}
            if tools != EXPECTED:
                raise RuntimeError(f"Unexpected tool surface: {sorted(tools)}")
            missing = await client.call_tool("codexwright_status", {"session_id": "ses_missing"})
            if not missing.is_error or missing.structured_content["error"]["code"] != "not_found":
                raise RuntimeError("Missing status did not fail closed")
            return initialized.server_info.version


def main():
    import codexwright

    print(f"codexwright {codexwright.__version__}")
    skill_root = importlib.resources.files("codexwright").joinpath("skill")
    for name in ("codexwright", "codexwright-build", "codexwright-eval", "codexwright-deploy", "codexwright-observe"):
        if not (skill_root / name / "SKILL.md").is_file():
            raise RuntimeError(f"Packaged Skill is missing: {name}")
    for reference in ("recipes.md", "troubleshooting.md"):
        if not (skill_root / "codexwright" / "references" / reference).is_file():
            raise RuntimeError(f"Packaged Skill reference is missing: {reference}")
    distribution = importlib.metadata.distribution("codexwright")
    names = [str(item) for item in distribution.files or []]
    if not any(name.endswith("LICENSE") for name in names):
        raise RuntimeError("License file is missing from the installed distribution")
    with tempfile.TemporaryDirectory(prefix="codexwright-wheel-") as home:
        version = asyncio.run(probe(home))
        if version != codexwright.__version__:
            raise RuntimeError("MCP server version does not match the package")
    info = subprocess.run([sys.executable, "-m", "codexwright.cli", "info"], capture_output=True, text=True, timeout=30)
    if info.returncode != 0 or codexwright.__version__ not in info.stdout:
        raise RuntimeError("Installed CLI info failed")
    print(json.dumps({"status": "passed", "tools": len(EXPECTED), "version": version}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
