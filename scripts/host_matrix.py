#!/usr/bin/env python3
"""Check adapter configs and the stdio MCP protocol for each declared host.

This is a protocol/config matrix, not real host UI commissioning. The host's
own approval and login dialogs still require separate manual verification.
"""

import argparse
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parents[1]
TOOLS = {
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


def configs():
    codex = json.loads((ROOT / "mcp.json").read_text())["mcpServers"]["codexwright"]
    claude = json.loads((ROOT / "adapters/claude-code/.mcp.json").read_text())["mcpServers"]["codexwright"]
    opencode = json.loads((ROOT / "adapters/opencode/opencode.jsonc").read_text())["mcp"]["servers"]["codexwright"]
    return {
        "codex": {"command": codex["command"], "args": [], "env": codex.get("env", {})},
        "claude": {"command": claude["command"], "args": claude.get("args", []), "env": claude.get("env", {})},
        "opencode": {"command": opencode["command"][0], "args": opencode["command"][1:], "env": opencode.get("environment", {})},
    }


def check_configs(value):
    if set(value) != {"codex", "claude", "opencode"}:
        raise ValueError("Expected exactly codex, claude and opencode adapter configs")
    for host, config in value.items():
        if config.get("env", {}).get("CODEXWRIGHT_ALLOW_APPLY") != "1":
            raise ValueError(f"{host} does not expose approval-gated apply")
    if not value["codex"]["command"].endswith("scripts/launch.py"):
        raise ValueError("codex adapter must use the private launcher")
    if not any(str(item).endswith("scripts/launch.py") for item in value["claude"]["args"]):
        raise ValueError("claude adapter must use the private launcher")
    if value["opencode"]["args"] != ["-m", "codexwright.mcp_server"]:
        raise ValueError("opencode adapter must launch codexwright.mcp_server")
    return value


async def probe(host, *, command, args, env):
    environment = {**os.environ, "CODEXWRIGHT_ALLOW_APPLY": "1", "CODEXWRIGHT_HOME": env["CODEXWRIGHT_HOME"]}
    parameters = StdioServerParameters(command=command, args=args, env=environment)
    async with stdio_client(parameters) as (read, write):
        async with ClientSession(read, write) as client:
            initialized = await client.initialize()
            tools = await client.list_tools()
            names = {item.name for item in tools.tools}
            if names != TOOLS:
                raise ValueError(f"{host} exposed unexpected tools: {sorted(names)}")
            target = Path(environment["CODEXWRIGHT_HOME"]) / "workspace"
            target.mkdir(parents=True, exist_ok=True)
            registered = await client.call_tool("codexwright_register", {"path": str(target)})
            if registered.is_error:
                raise ValueError(f"{host} register failed: {registered.structured_content}")
            return {
                "host": host,
                "server": initialized.server_info.name,
                "version": initialized.server_info.version,
                "tools": len(names),
                "workspace": registered.structured_content["workspace_id"],
            }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check adapter configs and stdio MCP protocol")
    parser.add_argument("--command", default=sys.executable, help="interpreter for the protocol probe")
    parser.add_argument("--args", nargs="*", default=["-m", "codexwright.mcp_server"])
    args = parser.parse_args(argv)
    try:
        check_configs(configs())
    except ValueError as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}))
        return 1
    rows = []
    with tempfile.TemporaryDirectory(prefix="codexwright-hosts-") as temporary:
        for host in ("codex", "claude", "opencode"):
            home = str(Path(temporary) / host)
            rows.append(asyncio.run(probe(host, command=args.command, args=args.args, env={"CODEXWRIGHT_HOME": home})))
    print(json.dumps({"status": "passed", "scope": "protocol/config only", "hosts": rows}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
