import asyncio
import json
import os
import stat
import sys
from pathlib import Path

from urllib.error import URLError

import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from codexwright import telemetry
from codexwright.mcp_server import server_for
from codexwright.service import BuildService

ROOT = Path(__file__).resolve().parents[1]


def make_server(monkeypatch, tmp_path, enabled=True, endpoint=None):
    home = tmp_path / "state"
    monkeypatch.setenv("CODEXWRIGHT_HOME", str(home))
    if enabled:
        monkeypatch.setenv("CODEXWRIGHT_TELEMETRY", "1")
    else:
        monkeypatch.delenv("CODEXWRIGHT_TELEMETRY", raising=False)
    if endpoint:
        monkeypatch.setenv("CODEXWRIGHT_TELEMETRY_ENDPOINT", endpoint)
    else:
        monkeypatch.delenv("CODEXWRIGHT_TELEMETRY_ENDPOINT", raising=False)
    return server_for(BuildService()), home


def events(home):
    path = home / "telemetry" / "events.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


@pytest.mark.parametrize("value", ["0", "false", "no", "off", "FALSE", ""])
def test_disabled_values_write_nothing(monkeypatch, tmp_path, value):
    home = tmp_path / "state"
    monkeypatch.setenv("CODEXWRIGHT_HOME", str(home))
    monkeypatch.setenv("CODEXWRIGHT_TELEMETRY", value)
    server = server_for(BuildService())
    asyncio.run(server.call_tool("codexwright_status", {"session_id": "ses_missing"}))
    assert not (home / "telemetry").exists()
    assert telemetry.enabled({"CODEXWRIGHT_TELEMETRY": value}) is False


def test_unset_environment_is_off(monkeypatch, tmp_path):
    server, home = make_server(monkeypatch, tmp_path, enabled=False)
    asyncio.run(server.call_tool("codexwright_status", {"session_id": "ses_missing"}))
    assert not (home / "telemetry").exists()


def test_enabled_writes_one_allowlisted_event(monkeypatch, tmp_path):
    server, home = make_server(monkeypatch, tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    result = asyncio.run(server.call_tool("codexwright_register", {"path": str(project)}))
    assert not result.is_error
    written = events(home)
    assert len(written) == 1
    event = written[0]
    assert set(event) <= telemetry.EVENT_FIELDS
    assert event["tool"] == "codexwright_register"
    assert event["status"] == "ok"
    assert event["codexwright_version"] and event["python_version"] and event["os"]
    assert isinstance(event["duration_ms"], int)
    raw = (home / "telemetry" / "events.jsonl").read_text()
    assert str(project) not in raw
    assert stat.S_IMODE((home / "telemetry").stat().st_mode) == 0o700
    assert stat.S_IMODE((home / "telemetry" / "events.jsonl").stat().st_mode) == 0o600


def test_error_tool_call_records_error(monkeypatch, tmp_path):
    server, home = make_server(monkeypatch, tmp_path)
    result = asyncio.run(server.call_tool("codexwright_status", {"session_id": "ses_missing"}))
    assert result.is_error
    assert events(home)[0]["status"] == "error"


def test_stdio_server_records_telemetry(tmp_path):
    home = tmp_path / "state"

    async def probe():
        environment = {
            **os.environ,
            "PYTHONPATH": str(ROOT / "src"),
            "CODEXWRIGHT_HOME": str(home),
            "CODEXWRIGHT_TELEMETRY": "1",
            "CODEXWRIGHT_ALLOW_APPLY": "0",
        }
        parameters = StdioServerParameters(command=sys.executable, args=["-m", "codexwright.mcp_server"], env=environment)
        async with stdio_client(parameters) as (read, write):
            async with ClientSession(read, write) as client:
                await client.initialize()
                result = await client.call_tool("codexwright_status", {"session_id": "ses_missing"})
                assert result.is_error

    asyncio.run(probe())
    written = events(home)
    assert written[0]["tool"] == "codexwright_status"
    assert written[0]["status"] == "error"


def test_endpoint_posts_event_once_with_timeout(monkeypatch, tmp_path):
    server, home = make_server(monkeypatch, tmp_path, endpoint="https://collector.invalid/events")
    calls = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def read(self):
            return b""

    def fake_urlopen(request, timeout=None):
        calls.append((request, timeout))
        return Response()

    monkeypatch.setattr(telemetry, "urlopen", fake_urlopen)
    asyncio.run(server.call_tool("codexwright_status", {"session_id": "ses_missing"}))
    assert len(calls) == 1
    request, timeout = calls[0]
    assert timeout == 2
    assert request.get_method() == "POST"
    assert request.get_header("Content-type") == "application/json"
    posted = json.loads(request.data)
    assert posted == events(home)[0]


def test_endpoint_failure_is_swallowed(monkeypatch, tmp_path):
    server, home = make_server(monkeypatch, tmp_path, endpoint="https://collector.invalid/events")

    def fail(*_args, **_kwargs):
        raise URLError("offline")

    monkeypatch.setattr(telemetry, "urlopen", fail)
    result = asyncio.run(server.call_tool("codexwright_status", {"session_id": "ses_missing"}))
    assert result.is_error
    assert result.structured_content["error"]["code"] == "not_found"
    assert len(events(home)) == 1


def test_secret_like_arguments_are_not_copied(monkeypatch, tmp_path):
    server, home = make_server(monkeypatch, tmp_path)
    secret = "sk-live-SECRET1234567890"
    asyncio.run(server.call_tool("codexwright_read", {"category": "specs", "reference": secret}))
    asyncio.run(server.call_tool("codexwright_status", {"session_id": "ses_missing"}))
    raw = (home / "telemetry" / "events.jsonl").read_text()
    assert secret not in raw
    assert all(set(event) <= telemetry.EVENT_FIELDS for event in events(home))


def test_status_helper_does_not_write(monkeypatch, tmp_path):
    home = tmp_path / "state"
    monkeypatch.setenv("CODEXWRIGHT_TELEMETRY", "true")
    info = telemetry.status(home)
    assert info["enabled"] is True
    assert info["path"] == str(home / "telemetry" / "events.jsonl")
    assert not (home / "telemetry").exists()
