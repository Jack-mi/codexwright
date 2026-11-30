import asyncio
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from types import SimpleNamespace

import pytest

from codexwright import review_server
from codexwright.mcp_contracts import PublicApplyRequest
from codexwright.mcp_interaction import apply as mcp_apply
from codexwright.review_server import build_server
from codexwright.service import BuildService
from codexwright.store import digest, identifier
from codexwright.workspace import snapshot
from test_service import setup_workspace


LARGE = "# " + "y" * 25000 + "\nVALUE = 1\n"


def prepared(service, root, workspace, spec, content="print('fixture')\n"):
    """Same prepared-proposal shape as tests/test_service.py, with an optional large diff."""
    session = service.new_session(workspace["id"])
    spec = service.save_spec(session, spec)
    baseline = snapshot(root)
    proposal_id = identifier("prop")
    proposal = {"id": proposal_id, "session_id": session["id"], "workspace_id": workspace["id"], "spec_revision": spec.revision, "spec_hash": digest(spec.model_dump(mode="json")), "workspace_snapshot": baseline, "changes": [{"path": "run_workflow.py", "action": "write", "content": content}], "write_roots": ["."], "verification": {"status": "passed"}, "status": "prepared"}
    service.store.write("proposals", proposal_id, proposal)
    return proposal, session


def review_offsets(service, proposal_id):
    offsets, offset = [], 0
    while offset is not None:
        page = service.read("proposals", proposal_id, offset=offset, limit=12000)
        offsets.append(offset)
        offset = page["next_offset"]
    return offsets


def fetch(url, data=None):
    encoded = urllib.parse.urlencode(data).encode() if data is not None else None
    try:
        with urllib.request.urlopen(url, data=encoded, timeout=10) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


class ReviewHarness:
    def __init__(self, service, confirmer=None):
        self.httpd, self.base, self.token = build_server(service, confirmer=confirmer, allow_non_tty=True)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_exc):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=10)

    def url(self, path):
        return f"{self.base}{path}?token={self.token}"

    def get(self, path):
        return fetch(self.url(path))

    def post(self, path, **form):
        return fetch(self.url(path), {**form, "token": self.token})


def approvals(service):
    directory = service.store.home / "approvals"
    return list(directory.glob("*.json")) if directory.is_dir() else []


def test_dashboard_walks_every_page_and_approves_exact_proposal(tmp_path, spec):
    service, root, workspace = setup_workspace(tmp_path)
    proposal, _ = prepared(service, root, workspace, spec, content=LARGE)
    record = service.public_apply({"proposal_id": proposal["id"], "idempotency_key": "local-one"})
    assert record["phase"] == "reviewing"
    offsets = review_offsets(service, proposal["id"])
    assert len(offsets) >= 3
    dialogs = []

    def confirmer(current, files, proposal_hash):
        dialogs.append((current["id"], files, proposal_hash))
        return True

    with ReviewHarness(service, confirmer) as harness:
        status, body = harness.get("/")
        assert status == 200
        for value in (record["id"], proposal["id"], workspace["id"], "local-one", "passed"):
            assert value in body
        status, body = harness.get("/review/" + record["id"])
        assert status == 200 and "Page 1" in body and "run_workflow.py" in body
        for number, _offset in enumerate(offsets[1:], start=2):
            status, body = harness.post("/review/" + record["id"], action="next")
            assert status == 200 and f"Page {number}" in body
            assert ('value="approve"' in body) == (number == len(offsets))
        assert "next_offset end" in body
        status, body = harness.post("/review/" + record["id"], action="approve")
        assert status == 200 and "codexwright_apply" in body and "local-one" in body
        assert dialogs == [(proposal["id"], ["run_workflow.py"], record["proposal_hash"])]
        status, _body = harness.post("/review/" + record["id"], action="approve")
        assert status == 409

    approved = service.store.read("apply_requests", record["id"])
    assert approved["phase"] == "approved"
    assert approved["review_owner"] == "local_ui"
    assert approved["reviewed_pages"] == offsets
    assert approved["approved_at"] > 0 and approved["approval_reference"]
    approval = service.store.read("approvals", approved["approval_reference"])
    assert approval["proposal_id"] == proposal["id"]
    assert approval["proposal_hash"] == digest(proposal)
    assert approval["actor"] == "local_ui"
    assert dialogs == [(proposal["id"], ["run_workflow.py"], record["proposal_hash"])]
    assert len(approvals(service)) == 1
    assert service.status(run_id=record["run_id"])["status"] == "approval_required"
    assert service.public_apply_result(approved)["status"] == "approval_required"

    result = asyncio.run(service.apply(service.approved_request(approved)))
    assert result["status"] == "completed", result
    assert (root / "run_workflow.py").read_text() == LARGE
    assert service.store.read("approvals", approved["approval_reference"])["used"] is True


def test_token_is_required_on_every_get_and_post(tmp_path, spec):
    service, root, workspace = setup_workspace(tmp_path)
    proposal, _ = prepared(service, root, workspace, spec)
    record = service.public_apply({"proposal_id": proposal["id"], "idempotency_key": "token-check"})
    page_path = "/review/" + record["id"]
    with ReviewHarness(service) as harness:
        assert fetch(f"{harness.base}/?token=wrong")[0] == 403
        assert fetch(f"{harness.base}/")[0] == 403
        assert fetch(f"{harness.base}{page_path}?token=wrong")[0] == 403
        assert fetch(f"{harness.base}{page_path}")[0] == 403
        assert fetch(harness.url(page_path), {"action": "approve", "token": "wrong"})[0] == 403
        assert harness.get(page_path)[0] == 200
    assert service.store.read("apply_requests", record["id"])["phase"] == "reviewing"
    assert approvals(service) == []
    assert not list(root.iterdir())


def test_decline_finishes_run_with_permission_denied(tmp_path, spec):
    service, root, workspace = setup_workspace(tmp_path)
    proposal, _ = prepared(service, root, workspace, spec)
    record = service.public_apply({"proposal_id": proposal["id"], "idempotency_key": "decline-me"})
    with ReviewHarness(service) as harness:
        assert harness.get("/review/" + record["id"])[0] == 200
        status, body = harness.post("/review/" + record["id"], action="decline")
        assert status == 200 and "Declined" in body
    current = service.store.read("apply_requests", record["id"])
    assert current["phase"] == "finished"
    run = service.store.read("runs", current["run_id"])
    assert run["status"] == "failed"
    assert run["result"]["error"]["code"] == "permission_denied"
    assert run["result"]["summary"] == "User declined in local review"
    assert service.public_apply_result(current)["status"] == "failed"
    assert approvals(service) == []
    assert not list(root.iterdir())


def test_expired_review_cannot_approve(tmp_path, spec):
    service, root, workspace = setup_workspace(tmp_path)
    proposal, _ = prepared(service, root, workspace, spec)
    record = service.public_apply({"proposal_id": proposal["id"], "idempotency_key": "expired"})
    record["expires_at"] = time.time() - 1
    service.store.write("apply_requests", record["id"], record)
    with ReviewHarness(service, lambda *_: pytest.fail("expired review must not open a dialog")) as harness:
        status, body = harness.post("/review/" + record["id"], action="approve")
        assert status == 409 and "expired" in body.lower()
    assert service.store.read("apply_requests", record["id"])["phase"] == "reviewing"
    assert approvals(service) == []


def test_stale_proposal_hash_cannot_approve(tmp_path, spec):
    service, root, workspace = setup_workspace(tmp_path)
    proposal, _ = prepared(service, root, workspace, spec)
    record = service.public_apply({"proposal_id": proposal["id"], "idempotency_key": "stale"})
    service.store.write("proposals", proposal["id"], {**proposal, "operation": "edit"})
    with ReviewHarness(service, lambda *_: pytest.fail("stale review must not open a dialog")) as harness:
        status, body = harness.post("/review/" + record["id"], action="approve")
        assert status == 409 and "changed" in body
    assert service.store.read("apply_requests", record["id"])["phase"] == "reviewing"
    assert approvals(service) == []


def test_cancelled_native_dialog_leaves_request_open(tmp_path, spec):
    service, root, workspace = setup_workspace(tmp_path)
    proposal, _ = prepared(service, root, workspace, spec)
    record = service.public_apply({"proposal_id": proposal["id"], "idempotency_key": "cancel-me"})
    calls = []

    def confirmer(current, files, proposal_hash):
        calls.append((current["id"], files, proposal_hash))
        return False

    with ReviewHarness(service, confirmer) as harness:
        assert harness.get("/review/" + record["id"])[0] == 200
        status, body = harness.post("/review/" + record["id"], action="approve")
        assert status == 200 and "cancelled" in body.lower()
    assert calls == [(proposal["id"], ["run_workflow.py"], record["proposal_hash"])]
    assert service.store.read("apply_requests", record["id"])["phase"] == "reviewing"
    assert approvals(service) == []
    assert not list(root.iterdir())


def test_mcp_apply_executes_local_approval_without_prompting(tmp_path, spec):
    service, root, workspace = setup_workspace(tmp_path)
    proposal, _ = prepared(service, root, workspace, spec)
    record = service.public_apply({"proposal_id": proposal["id"], "idempotency_key": "local-mcp"})
    with ReviewHarness(service, lambda *_: True) as harness:
        assert harness.get("/review/" + record["id"])[0] == 200
        assert harness.post("/review/" + record["id"], action="approve")[0] == 200
    request = PublicApplyRequest.model_validate({"proposal_id": proposal["id"], "idempotency_key": "local-mcp"})
    result = asyncio.run(mcp_apply(service, request, object(), None))
    assert result["status"] == "completed", result
    assert result["run_id"] == record["run_id"]
    assert (root / "run_workflow.py").is_file()
    run = service.store.read("runs", record["run_id"])
    assert run["status"] == "completed" and run["result"]["status"] == "completed"


def test_non_tty_startup_is_refused(tmp_path, monkeypatch):
    service = BuildService(tmp_path / "state")
    monkeypatch.setattr(review_server.sys, "stdout", SimpleNamespace(isatty=lambda: False))
    with pytest.raises(RuntimeError, match="interactive terminal"):
        build_server(service, allow_non_tty=False)


def test_confirm_native_macos_requires_the_approve_button(monkeypatch):
    calls = []

    def run(argv, **_kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0, stdout="button returned:Approve\n")

    monkeypatch.setattr(review_server.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(review_server.subprocess, "run", run)
    assert review_server.confirm_native({"id": "prop_demo", "spec_revision": 1}, ["a.py"], "a" * 64) is True
    assert calls and calls[0][0] == "osascript"

    monkeypatch.setattr(review_server.subprocess, "run", lambda *_a, **_k: SimpleNamespace(returncode=1, stdout=""))
    assert review_server.confirm_native({"id": "prop_demo", "spec_revision": 1}, ["a.py"], "a" * 64) is False


def test_confirm_native_linux_falls_back_to_kdialog(monkeypatch):
    calls = []

    def run(argv, **_kwargs):
        calls.append(argv[0])
        if argv[0] == "zenity":
            raise FileNotFoundError
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr(review_server.platform, "system", lambda: "Linux")
    monkeypatch.setattr(review_server.subprocess, "run", run)
    assert review_server.confirm_native({"id": "prop_demo", "spec_revision": 1}, ["a.py"], "a" * 64) is True
    assert calls == ["zenity", "kdialog"]


def test_confirm_native_fails_closed_without_a_supported_dialog(monkeypatch):
    monkeypatch.setattr(review_server.platform, "system", lambda: "Windows")
    with pytest.raises(review_server.ReviewError, match="No native confirmation"):
        review_server.confirm_native({"id": "prop_demo", "spec_revision": 1}, ["a.py"], "a" * 64)

    def missing(*_args, **_kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(review_server.platform, "system", lambda: "Linux")
    monkeypatch.setattr(review_server.subprocess, "run", missing)
    with pytest.raises(review_server.ReviewError, match="zenity or kdialog"):
        review_server.confirm_native({"id": "prop_demo", "spec_revision": 1}, ["a.py"], "a" * 64)
