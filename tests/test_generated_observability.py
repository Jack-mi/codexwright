import asyncio
import importlib.util
import json
import sys
from types import SimpleNamespace

import pytest

from codexwright.target import scaffold


def load(root):
    module_spec = importlib.util.spec_from_file_location("generated_observability_fixture", root / "run_workflow.py")
    module = importlib.util.module_from_spec(module_spec)
    sys.modules.pop("execution", None)
    sys.path.insert(0, str(root))
    try:
        module_spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def usage():
    return SimpleNamespace(total=SimpleNamespace(total_tokens=100), last=SimpleNamespace(total_tokens=100, input_tokens=60, output_tokens=40))


class FakeCodex:
    starts = []

    def __init__(self, config=None):
        self.config = config

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def thread_start(self, **kwargs):
        self.starts.append(kwargs)
        return FakeThread(f"thread_{len(self.starts)}")

    async def thread_resume(self, thread_id, **kwargs):
        return FakeThread(thread_id)


class FakeThread:
    def __init__(self, name):
        self.id = name

    async def turn(self, value, **kwargs):
        schema = kwargs.get("output_schema")

        class Handle:
            id = "turn_fixture"

            async def run(self):
                await asyncio.sleep(0.005)
                return SimpleNamespace(id=self.id, status="completed", error=None, final_response=json.dumps({"value": "OK"}) if schema else "READY", usage=usage(), items=[])

            async def interrupt(self):
                pass

        return Handle()


@pytest.fixture
def generated(tmp_path, spec, monkeypatch):
    root = tmp_path / "generated"
    root.mkdir()
    scaffold(root, spec)
    module = load(root)
    monkeypatch.setattr(module, "AsyncCodex", FakeCodex)
    FakeCodex.starts = []
    return module


@pytest.fixture
def run_state(generated, tmp_path):
    state = asyncio.run(generated.run({"value": "hello"}, state_path=tmp_path / "runs" / "run-1.json"))
    return generated, state, tmp_path / "runs"


def attributes(span):
    return {item["key"]: item["value"] for item in span["attributes"]}


def test_trace_state_has_root_and_packet_spans(generated, run_state):
    _, state, _ = run_state
    assert isinstance(state["started_at"], float) and isinstance(state["finished_at"], float)
    packet_record = state["packets"]["normalize"]
    assert isinstance(packet_record["started_at"], float) and isinstance(packet_record["finished_at"], float)
    document = generated.trace_state(state, "run-1")
    spans = document["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert len(spans) == 1 + len(state["packets"])
    root, packet = spans
    assert root["name"] == "workflow.run"
    assert len(root["traceId"]) == 32 and len(root["spanId"]) == 16
    assert int(root["endTimeUnixNano"]) > int(root["startTimeUnixNano"])
    root_attributes = attributes(root)
    assert root_attributes["codexwright.spec_revision"]["intValue"] == str(generated.SPEC["revision"])
    assert root_attributes["codexwright.status"]["stringValue"] == "passed"
    assert root_attributes["codexwright.tokens"]["intValue"] == "100"
    assert root_attributes["codexwright.turns"]["intValue"] == "1"
    assert int(root_attributes["codexwright.duration_ms"]["intValue"]) >= 0
    assert packet["parentSpanId"] == root["spanId"]
    assert packet["traceId"] == root["traceId"]
    assert len(packet["spanId"]) == 16
    assert int(packet["endTimeUnixNano"]) > int(packet["startTimeUnixNano"])
    packet_attributes = attributes(packet)
    assert packet_attributes["codexwright.packet.id"]["stringValue"] == "normalize"
    assert packet_attributes["codexwright.packet.status"]["stringValue"] == "passed"
    assert packet_attributes["codexwright.packet.tokens"]["intValue"] == "100"
    assert packet_attributes["codexwright.thread_id"]["stringValue"] == "thread_1"
    assert packet_attributes["codexwright.turn_id"]["stringValue"] == "turn_fixture"


def test_cost_state_reports_usage_and_not_a_bill(generated, run_state):
    _, state, _ = run_state
    cost = generated.cost_state(state)
    assert cost["tokens"] == 100
    assert cost["turns"] == 1
    assert isinstance(cost["duration_ms"], int) and cost["duration_ms"] >= 0
    assert cost["not_a_bill"] is True
    priced = generated.cost_state(state, input_price_per_m=1.0, output_price_per_m=2.0)
    assert priced["input_tokens"] == 60 and priced["output_tokens"] == 40
    assert priced["estimated_total_cost"] == 0.00014
    assert priced["not_a_bill"] is True


def test_cost_cli_prints_json(run_state, monkeypatch, capsys):
    generated, _, state_dir = run_state
    monkeypatch.setattr(sys, "argv", ["run_workflow.py", "cost", "--run-id", "run-1", "--state-dir", str(state_dir), "--input-price-per-m", "1", "--output-price-per-m", "2"])
    assert generated.main() == 0
    assert json.loads(capsys.readouterr().out)["estimated_total_cost"] == 0.00014


def test_trace_endpoint_posts_otlp_json(run_state, monkeypatch, capsys):
    generated, _, state_dir = run_state
    captured = {}

    class Response:
        status = 202

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(request, timeout=0):
        captured["url"] = request.full_url
        captured["headers"] = {key.lower(): value for key, value in dict(request.header_items()).items()}
        captured["body"] = json.loads(request.data)
        captured["timeout"] = timeout
        return Response()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    monkeypatch.setattr(sys, "argv", ["run_workflow.py", "trace", "--run-id", "run-1", "--state-dir", str(state_dir), "--endpoint", "http://collector/v1/traces"])
    assert generated.main() == 0
    assert captured["url"] == "http://collector/v1/traces"
    assert captured["headers"]["content-type"] == "application/json"
    assert captured["timeout"] == 10
    assert captured["body"]["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["name"] == "workflow.run"
    summary = json.loads(capsys.readouterr().out)
    assert summary["status"] == "exported" and summary["http_status"] == 202


@pytest.mark.parametrize("operation", ["status", "verify", "trace", "cost"])
def test_checkpoint_operations_fail_clearly_when_missing(generated, tmp_path, monkeypatch, operation):
    monkeypatch.setattr(sys, "argv", ["run_workflow.py", operation, "--run-id", "absent", "--state-dir", str(tmp_path / "runs")])
    with pytest.raises(ValueError, match="Checkpoint not found"):
        generated.main()
