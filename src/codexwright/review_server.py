"""Local human review dashboard and native approval bridge (stdlib only).

This server is a human channel, not a model channel. The HTTP token gates the
dashboard; the native system dialog is the actual consent boundary.
"""

import argparse
import html
import json
import platform
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .errors import CodexwrightError
from .store import digest

PAGE_LIMIT = 12000
MAX_BODY = 100_000
MAX_DIALOG_SECONDS = 600


class ReviewError(Exception):
    """A review state problem rendered to the human rather than raised to a model."""


def confirm_native(proposal, files, proposal_hash):
    """Ask the human in a native system dialog; return False on cancel, fail closed otherwise."""
    message = (
        f"Proposal {proposal.get('id')} | {len(files)} file(s) | "
        f"revision {proposal.get('spec_revision')} | hash {proposal_hash[:12]}\n\n"
        "Approve this exact proposal? This permits its declared live check before applying files."
    )
    system = platform.system()
    if system == "Darwin":
        script = (
            "display dialog " + json.dumps(message)
            + ' buttons {"Cancel","Approve"} default button "Cancel"'
            + ' with title "codexwright local review" with icon caution'
        )
        try:
            result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=MAX_DIALOG_SECONDS)
        except FileNotFoundError as exc:
            raise ReviewError("macOS osascript is unavailable; no native confirmation is possible") from exc
        return result.returncode == 0 and "Approve" in result.stdout
    if system == "Linux":
        for command in (
            ["zenity", "--question", "--title", "codexwright local review", "--text", message],
            ["kdialog", "--yesno", message, "--title", "codexwright local review"],
        ):
            try:
                result = subprocess.run(command, capture_output=True, text=True, timeout=MAX_DIALOG_SECONDS)
            except FileNotFoundError:
                continue
            return result.returncode == 0
        raise ReviewError("No native Linux dialog tool (zenity or kdialog) is available")
    raise ReviewError(f"No native confirmation dialog is supported on {system or 'this platform'}")


def _esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def _when(timestamp):
    try:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(float(timestamp)))
    except (TypeError, ValueError, OSError):
        return "unknown"


_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f6f3ec;color:#1c1b18;font:16px/1.55 "Iowan Old Style","Palatino Linotype",Georgia,serif}
main{max-width:1000px;margin:0 auto;padding:32px 24px 64px}
h1{font-size:1.55rem;letter-spacing:.01em;margin:0 0 .4rem}
h2{font-size:1.1rem;margin:1.8rem 0 .5rem}
code,pre,.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
table{width:100%;border-collapse:collapse;background:#fffdf7;box-shadow:0 1px 0 #e2dccd}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #eee6d6;vertical-align:top;font-size:.9rem}
th{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;color:#6b6455}
pre{background:#16150f;color:#e9e4d6;padding:16px;border-radius:6px;overflow:auto;font-size:.82rem;line-height:1.45;max-height:60vh;white-space:pre-wrap;word-break:break-word}
a{color:#8a4b16}
dl{display:grid;grid-template-columns:max-content 1fr;gap:4px 18px;background:#fffdf7;border:1px solid #eee6d6;border-radius:6px;padding:12px 16px}
dt{color:#6b6455;font-size:.8rem;text-transform:uppercase;letter-spacing:.06em}
dd{margin:0;overflow-wrap:anywhere}
.actions{display:flex;gap:12px;margin:18px 0 8px;flex-wrap:wrap}
button{font:inherit;padding:8px 18px;border-radius:5px;border:1px solid #c9bfa8;background:#fffdf7;cursor:pointer}
button.primary{background:#8a4b16;border-color:#8a4b16;color:#fff8ee}
.hint{color:#6b6455;font-size:.88rem}
.error{color:#8c1c13}
"""


def _document(title, body):
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{_esc(title)}</title><style>{_CSS}</style></head>"
        f"<body><main><h1>{_esc(title)}</h1>{body}</main></body></html>"
    )


def _send(handler, status, title, body):
    data = _document(title, body).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Referrer-Policy", "no-referrer")
    handler.send_header("X-Frame-Options", "DENY")
    handler.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class Dashboard:
    def __init__(self, service, confirmer=None):
        self.service = service
        self.confirmer = confirmer or confirm_native
        self.token = secrets.token_urlsafe(24)
        self._guard = threading.Lock()
        self._visited = {}

    # -- routing ---------------------------------------------------------
    def handler(self):
        dashboard = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "codexwright-review"
            sys_version = ""

            def log_message(self, *_args):
                pass  # request paths carry the token; never log them

            def do_GET(self):
                dashboard.handle(self, post=False)

            def do_POST(self):
                dashboard.handle(self, post=True)

            def do_HEAD(self):
                self.send_response(405)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()

        return Handler

    def handle(self, handler, *, post):
        parsed = urlparse(handler.path)
        form = self._form(handler) if post else {}
        token = form.get("token") or (parse_qs(parsed.query).get("token") or [""])[0]
        if not isinstance(token, str) or not token.isascii() or not secrets.compare_digest(token, self.token):
            _send(handler, 403, "Forbidden", "<p>Missing or invalid review token. Use the URL printed by the review server.</p>")
            return
        path = parsed.path
        if path == "/":
            if post:
                _send(handler, 405, "Method not allowed", "<p>Use the review page forms.</p>")
            else:
                _send(handler, 200, "Pending local reviews", self._dashboard())
            return
        if path.startswith("/review/"):
            apply_id = path[len("/review/"):]
            if not apply_id or "/" in apply_id:
                _send(handler, 404, "Not found", "<p>Unknown review page.</p>")
                return
            if post:
                self._action(handler, apply_id, form)
            else:
                self._review(handler, apply_id)
            return
        _send(handler, 404, "Not found", "<p>Unknown review page.</p>")

    @staticmethod
    def _form(handler):
        try:
            length = min(int(handler.headers.get("Content-Length") or 0), MAX_BODY)
        except (TypeError, ValueError):
            length = 0
        if length <= 0:
            return {}
        raw = handler.rfile.read(length).decode("utf-8", "replace")
        return {key: values[0] for key, values in parse_qs(raw).items()}

    # -- state -----------------------------------------------------------
    def _link(self, path):
        return f"{path}?token={self.token}"

    def _record(self, apply_id):
        try:
            return self.service.store.read("apply_requests", apply_id)
        except CodexwrightError:
            return None

    def _records(self):
        directory = self.service.store.home / "apply_requests"
        if not directory.is_dir():
            return []
        records = []
        for path in sorted(directory.glob("*.json")):
            try:
                record = self.service.store.read("apply_requests", path.stem)
            except (CodexwrightError, OSError):
                continue
            if record.get("phase") in {"reviewing", "approved"}:
                records.append(record)
        return sorted(records, key=lambda item: item.get("expires_at", 0))

    def _dashboard(self):
        rows = []
        for record in self._records():
            proposal = None
            try:
                proposal = self.service.store.read("proposals", record["proposal_id"])
            except CodexwrightError:
                pass
            files = [item.get("path", "?") for item in (proposal or {}).get("changes", [])]
            verification = ((proposal or {}).get("verification") or {}).get("status") or "unknown"
            file_cells = "<br>".join(f"<code>{_esc(name)}</code>" for name in files) or '<span class="hint">proposal unavailable</span>'
            rows.append(
                "<tr>"
                f'<td><a class="mono" href="{_esc(self._link("/review/" + record["id"]))}">{_esc(record["id"])}</a></td>'
                f'<td class="mono">{_esc(record.get("proposal_id"))}</td>'
                f'<td class="mono">{_esc(record.get("workspace_id"))}</td>'
                f"<td>{_esc(record.get('spec_revision'))}</td>"
                f"<td>{_esc(_when(record.get('expires_at')))}</td>"
                f"<td>{_esc(verification)}</td>"
                f"<td>{file_cells}</td>"
                f'<td class="mono">{_esc(record.get("key"))}</td>'
                f"<td>{_esc(record.get('phase'))}</td>"
                "</tr>"
            )
        if rows:
            body = (
                "<p class=\"hint\">Approval opens a native system dialog on this computer. The browser alone cannot approve.</p>"
                "<table><thead><tr><th>Apply</th><th>Proposal</th><th>Workspace</th><th>Revision</th>"
                "<th>Expires</th><th>Verification</th><th>Proposed files</th><th>Idempotency key</th><th>Phase</th></tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table>"
            )
        else:
            body = (
                "<p>No apply requests are waiting for local review.</p>"
                "<p class=\"hint\">Start one from your MCP host with <code>codexwright_apply</code>; "
                "approval must happen in this human channel.</p>"
            )
        return body

    # -- review pages ----------------------------------------------------
    def _review(self, handler, apply_id):
        record = self._record(apply_id)
        if record is None:
            _send(handler, 404, "Not found", "<p>Unknown apply request.</p>")
            return
        if record.get("phase") == "approved":
            _send(handler, 200, "Already approved", self._approved_body(record))
            return
        if record.get("phase") != "reviewing":
            _send(handler, 409, "Not awaiting review", "<p>This request is finished or no longer pending.</p>")
            return
        with self._guard:
            offsets = self._visited.setdefault(record["id"], [0])
            offset = offsets[-1]
        self._render_page(handler, record, offset)

    def _render_page(self, handler, record, offset):
        try:
            page = self.service.read("proposals", record["proposal_id"], offset=offset, limit=PAGE_LIMIT)
        except CodexwrightError as exc:
            _send(handler, 409, "Review unavailable", f"<p class=\"error\">{_esc(exc.message)}</p>")
            return
        with self._guard:
            offsets = self._visited.get(record["id"], [offset])
            number = offsets.index(offset) + 1 if offset in offsets else 1
        proposal = None
        try:
            proposal = self.service.store.read("proposals", record["proposal_id"])
        except CodexwrightError:
            pass
        files = [item.get("path", "?") for item in (proposal or {}).get("changes", [])]
        verification = ((proposal or {}).get("verification") or {}).get("status") or "unknown"
        expired = time.time() >= record.get("expires_at", 0)
        last = page["next_offset"] is None
        action = self._link("/review/" + record["id"])
        next_button = "" if last else (
            f'<form method="post" action="{_esc(action)}"><input type="hidden" name="token" value="{_esc(self.token)}">'
            '<button class="primary" name="action" value="next">Next</button></form>'
        )
        approve = "" if not last else (
            f'<form method="post" action="{_esc(action)}"><input type="hidden" name="token" value="{_esc(self.token)}">'
            '<button class="primary" name="action" value="approve">Approve</button></form>'
        )
        banner = '<p class="error">This review has expired; approval will be refused. Ask the host for a new apply request.</p>' if expired else ""
        body = (
            f"{banner}"
            "<dl>"
            f"<dt>Apply</dt><dd class=\"mono\">{_esc(record['id'])}</dd>"
            f"<dt>Proposal</dt><dd class=\"mono\">{_esc(record.get('proposal_id'))}</dd>"
            f"<dt>Workspace</dt><dd class=\"mono\">{_esc(record.get('workspace_id'))}</dd>"
            f"<dt>Spec revision</dt><dd>{_esc(record.get('spec_revision'))}</dd>"
            f"<dt>Expires</dt><dd>{_esc(_when(record.get('expires_at')))}</dd>"
            f"<dt>Verification</dt><dd>{_esc(verification)}</dd>"
            f"<dt>Proposed files</dt><dd>{'<br>'.join(f'<code>{_esc(name)}</code>' for name in files) or 'unknown'}</dd>"
            f"<dt>Idempotency key</dt><dd class=\"mono\">{_esc(record.get('key'))}</dd>"
            "</dl>"
            f"<pre>{_esc(page['content'])}</pre>"
            f"<p class=\"hint\">Page {number} &middot; next_offset {_esc('end' if last else page['next_offset'])}</p>"
            f'<div class="actions">{next_button}{approve}'
            f'<form method="post" action="{_esc(action)}"><input type="hidden" name="token" value="{_esc(self.token)}">'
            '<button name="action" value="decline">Decline</button></form></div>'
            '<p class="hint">Approve opens a native system dialog on this computer. '
            "Visit every page in order before approving.</p>"
        )
        _send(handler, 200, "Review " + record["id"], body)

    def _action(self, handler, apply_id, form):
        record = self._record(apply_id)
        if record is None:
            _send(handler, 404, "Not found", "<p>Unknown apply request.</p>")
            return
        action = form.get("action")
        if action == "next":
            self._next(handler, record)
        elif action == "approve":
            self._approve(handler, record)
        elif action == "decline":
            self._decline(handler, record)
        else:
            _send(handler, 400, "Invalid action", "<p>Unknown review action.</p>")

    def _next(self, handler, record):
        if record.get("phase") != "reviewing":
            _send(handler, 409, "Not awaiting review", "<p>This request is no longer pending.</p>")
            return
        with self._guard:
            offsets = self._visited.setdefault(record["id"], [0])
            offset = offsets[-1]
        try:
            page = self.service.read("proposals", record["proposal_id"], offset=offset, limit=PAGE_LIMIT)
        except CodexwrightError as exc:
            _send(handler, 409, "Review unavailable", f"<p class=\"error\">{_esc(exc.message)}</p>")
            return
        if page["next_offset"] is None:
            _send(handler, 409, "Last page", "<p>This is the last page; approve or decline.</p>")
            return
        with self._guard:
            self._visited[record["id"]].append(page["next_offset"])
        self._render_page(handler, record, page["next_offset"])

    def _complete_review(self, record):
        offsets = list(self._visited.get(record["id"]) or [])
        if not offsets or offsets[0] != 0:
            return False
        for index, offset in enumerate(offsets):
            page = self.service.read("proposals", record["proposal_id"], offset=offset, limit=PAGE_LIMIT)
            expected = page["next_offset"]
            if index + 1 < len(offsets):
                if expected != offsets[index + 1]:
                    return False
            elif expected is not None:
                return False
        return True

    def _blocking(self, record, proposal):
        if record.get("phase") != "reviewing":
            return "This request is no longer awaiting review."
        if time.time() >= record.get("expires_at", 0):
            return "Review expired; ask the host for a new apply request."
        if digest(proposal) != record.get("proposal_hash"):
            return "Proposal changed while it was being reviewed."
        if proposal.get("status") != "prepared":
            return "Proposal is no longer available to approve."
        if proposal.get("spec_revision") != record.get("spec_revision"):
            return "Proposal revision changed while it was being reviewed."
        try:
            session = self.service.store.read("sessions", proposal["session_id"])
        except CodexwrightError:
            return "Review session is missing."
        if session.get("spec_revision") != record.get("spec_revision"):
            return "Architecture revision changed while it was being reviewed."
        return None

    def _approve(self, handler, record):
        try:
            proposal = self.service.store.read("proposals", record["proposal_id"])
            problem = self._blocking(record, proposal)
            if problem:
                _send(handler, 409, "Approval refused", f'<p class="error">{_esc(problem)}</p><p>No approval was recorded.</p>')
                return
            if not self._complete_review(record):
                _send(handler, 409, "Approval refused", "<p>Visit every diff page in order before approving.</p>")
                return
            files = [item.get("path", "?") for item in proposal.get("changes", [])]
            try:
                allowed = self.confirmer(proposal, files, record["proposal_hash"])
            except ReviewError as exc:
                _send(handler, 503, "Approval unavailable", f'<p class="error">{_esc(str(exc))}</p><p>No approval was recorded.</p>')
                return
        except CodexwrightError as exc:
            _send(handler, 409, "Approval refused", f'<p class="error">{_esc(exc.message)}</p>')
            return
        if not allowed:
            _send(handler, 200, "Approval cancelled", "<p>Nothing was approved; the target is unchanged and this request stays open.</p>")
            return
        try:
            with self.service.store.lock(record["workspace_id"]):
                current = self.service.store.read("apply_requests", record["id"])
                proposal = self.service.store.read("proposals", current["proposal_id"])
                problem = self._blocking(current, proposal)
                if problem:
                    raise ReviewError(problem)
                approval = self.service.approve(current["proposal_id"], actor="local_ui", expected_proposal_hash=current["proposal_hash"])
                reviewed = list(self._visited.get(current["id"]) or [])
                current.update(
                    phase="approved",
                    approval_reference=approval["approval_reference"],
                    approved=approval,
                    approved_at=time.time(),
                    review_owner="local_ui",
                    reviewed_pages=reviewed,
                )
                self.service.store.write("apply_requests", current["id"], current)
        except (ReviewError, CodexwrightError) as exc:
            message = str(exc) if isinstance(exc, ReviewError) else exc.message
            _send(handler, 409, "Approval refused", f'<p class="error">{_esc(message)}</p><p>No approval was recorded and the target is unchanged.</p>')
            return
        _send(handler, 200, "Approved", self._approved_body(current))

    def _decline(self, handler, record):
        if record.get("phase") != "reviewing":
            _send(handler, 409, "Not awaiting review", "<p>This request is no longer pending.</p>")
            return
        try:
            self.service.fail_public_apply(record, CodexwrightError("permission_denied", "User declined in local review"))
        except CodexwrightError as exc:
            _send(handler, 409, "Decline refused", f'<p class="error">{_esc(exc.message)}</p>')
            return
        current = self.service.store.read("apply_requests", record["id"])
        if current.get("phase") == "reviewing":
            _send(handler, 409, "Decline refused", "<p>Another operation owns this workspace; retry in a moment.</p>")
            return
        _send(handler, 200, "Declined", "<p>The proposal was declined. The target is unchanged.</p><p class=\"hint\">Return to the host; this apply request will report <code>permission_denied</code>.</p>")

    @staticmethod
    def _approved_body(record):
        key = _esc(record.get("key"))
        reference = _esc(record.get("approval_reference"))
        return (
            "<p>This exact proposal is approved. The target has not been written yet.</p>"
            f"<p>Return to the host and call <code>codexwright_apply</code> with the SAME idempotency key "
            f"<code>{key}</code>.</p>"
            f"<p class=\"hint\">Approval reference <code>{reference}</code> is single-use and expires with the approval record.</p>"
        )


def _require_tty(allow_non_tty):
    if allow_non_tty or sys.stdout.isatty():
        return
    message = (
        "Refusing to start the review dashboard outside an interactive terminal. "
        "Run this command yourself in your own terminal so the approval token never reaches the model. "
        "Use --allow-non-tty only in tests."
    )
    print(message, file=sys.stderr)
    raise RuntimeError(message)


def build_server(service, *, confirmer=None, allow_non_tty=False, port=0):
    """Bind the dashboard and return (httpd, base_url, token); caller owns shutdown."""
    _require_tty(allow_non_tty)
    dashboard = Dashboard(service, confirmer)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), dashboard.handler())
    httpd.daemon_threads = True
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}", dashboard.token


def serve(service, confirmer=None, allow_non_tty=False, port=0, open_browser=False):
    httpd, base, token = build_server(service, confirmer=confirmer, allow_non_tty=allow_non_tty, port=port)
    url = f"{base}/?token={token}"
    print(f"codexwright local review: {url}", flush=True)
    print("Keep this terminal open. The token in this URL is required for every request; never paste it into model chat.", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv=None):
    from .service import BuildService

    parser = argparse.ArgumentParser(
        prog="python -m codexwright.review_server",
        description="Serve a local human review dashboard for pending codexwright apply requests.",
    )
    parser.add_argument("--port", type=int, default=0, help="127.0.0.1 port; 0 picks a free port")
    parser.add_argument("--home", default=None, help="codexwright state directory")
    parser.add_argument("--open", action="store_true", help="open the dashboard in the default browser")
    parser.add_argument("--allow-non-tty", action="store_true", help="tests only; never use from a model-driven shell")
    args = parser.parse_args(argv)
    try:
        serve(
            BuildService(args.home),
            allow_non_tty=args.allow_non_tty,
            port=args.port,
            open_browser=args.open,
        )
    except RuntimeError:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
