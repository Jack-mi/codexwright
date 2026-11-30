"""Opt-in, anonymous usage signals. Off unless explicitly enabled."""

import json
import os
import platform
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from . import __version__

ENABLE = "CODEXWRIGHT_TELEMETRY"
ENDPOINT = "CODEXWRIGHT_TELEMETRY_ENDPOINT"
TRUE_VALUES = {"1", "true", "yes", "on"}
EVENT_FIELDS = {
    "timestamp", "tool", "status", "duration_ms", "codexwright_version",
    "python_version", "os", "operation", "run_id", "session_id",
}
_ID = re.compile(r"(?:run|ses)_[A-Za-z0-9_-]{1,80}")
_OP = re.compile(r"[A-Za-z0-9_.-]{1,80}")


def enabled(environ=None):
    value = (os.environ if environ is None else environ).get(ENABLE, "")
    return value.strip().lower() in TRUE_VALUES


def status(home=None, environ=None):
    """Report telemetry configuration without writing anything."""
    environment = os.environ if environ is None else environ
    events = Path(home) / "telemetry" / "events.jsonl" if home else None
    return {
        "enabled": enabled(environment),
        "path": str(events) if events else None,
        "endpoint_configured": bool(environment.get(ENDPOINT, "").strip()),
    }


def status_of(result):
    return "error" if getattr(result, "is_error", False) else "ok"


def record(home, tool, outcome, duration_ms, *, result=None, environ=None):
    """Append one allowlisted event and optionally POST it. Never raises."""
    environment = os.environ if environ is None else environ
    try:
        if home is None or not enabled(environment):
            return False
        event = _event(tool, outcome, duration_ms, result)
        try:
            _write(Path(home), event)
        except OSError:
            pass
        endpoint = environment.get(ENDPOINT, "").strip()
        if endpoint:
            try:
                _post(endpoint, event)
            except Exception:
                pass
        return True
    except Exception:
        return False


def _event(tool, outcome, duration_ms, result):
    name = tool if isinstance(tool, str) else "unknown"
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool": re.sub(r"[^A-Za-z0-9_.-]", "", name)[:80] or "unknown",
        "status": "ok" if outcome == "ok" else "error",
        "duration_ms": max(0, int(round(duration_ms))),
        "codexwright_version": __version__,
        "python_version": platform.python_version(),
        "os": platform.system(),
    }
    content = getattr(result, "structured_content", None)
    if isinstance(content, dict):
        operation = content.get("operation")
        if isinstance(operation, str) and _OP.fullmatch(operation):
            event["operation"] = operation
        for field in ("run_id", "session_id"):
            value = content.get(field)
            if isinstance(value, str) and _ID.fullmatch(value):
                event[field] = value
    return event


def _write(home, event):
    directory = home / "telemetry"
    if directory.is_symlink():
        raise OSError("telemetry directory must not be a symlink")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(directory, 0o700)
    path = directory / "events.jsonl"
    if path.is_symlink():
        raise OSError("telemetry file must not be a symlink")
    flags = os.O_APPEND | os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(json.dumps(event, ensure_ascii=True, sort_keys=True) + "\n")
    os.chmod(path, 0o600)


def _post(endpoint, event):
    request = Request(
        endpoint,
        data=json.dumps(event, ensure_ascii=True).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=2) as response:
        response.read()
