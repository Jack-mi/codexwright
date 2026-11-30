# codexwright

![codexwright overview: materials to design and build, human-reviewed changes, verification-gated application, and a standalone Codex SDK workflow](docs/promotion/codexwright-workflow-overview.png)

### Build the workflow. Keep your coding agent.

**Design, build, and evolve agentic workflows with the Codex SDK, from the coding agent you already use.**

Bring a goal, code, a diagram, a failing trace, or an existing implementation. codexwright chooses the smallest useful architecture: an Agent, Skill, tool, or ordinary code, then turns it into a runnable, verifiable Codex SDK workflow. Use it inside Codex, Claude Code, OpenCode, or any MCP client.

codexwright is Skill guidance plus a local stdio MCP service. `invoke` prepares an exact proposal; `apply` writes only after human approval. The setup-only CLI installs the Skills and serves local review.

`0.5.0` · Codex SDK/runtime `0.167.0` · Python 3.10+

## Install

From source (no PyPI release yet):

```sh
git clone https://github.com/Jack-mi/codexwright.git codexwright
cd codexwright
python3 scripts/bootstrap.py
codex plugin marketplace add "$PWD"
codex plugin add codexwright@codexwright-local
```

Bootstrap installs a private builder at `~/.local/share/codexwright/venv` and leaves your target project untouched. For a custom location, pass `--environment` and use the interpreter it prints.

Install the Skills:

```sh
python3 -m pip install -e .
codexwright setup                                   # detected hosts, user scope
codexwright setup --host codex --scope project --project .
codexwright update                                  # refresh installed hosts
codexwright info                                    # versions and install status
```

`setup` installs the entry Skill plus the `codexwright-build`, `codexwright-eval`, `codexwright-deploy`, and `codexwright-observe` phase Skills. Once published, `uvx --from codexwright codexwright setup` works without a checkout.

Point your MCP client at the private interpreter:

```json
{
  "mcpServers": {
    "codexwright": {
      "command": "/absolute/path/from/bootstrap/bin/python",
      "args": ["-m", "codexwright.mcp_server"],
      "env": {"CODEXWRIGHT_ALLOW_APPLY": "1"}
    }
  }
}
```

`CODEXWRIGHT_ALLOW_APPLY=1` only exposes apply; approval is always human. `CODEXWRIGHT_HOME` selects state, `CODEXWRIGHT_MODEL` optionally selects the model.

## Use

Ask the Skill to preflight, register a project, and invoke with a goal plus a stable idempotency key. These are MCP tool arguments, not shell commands:

```text
codexwright_preflight({})
codexwright_register({"path": "/absolute/project"})
codexwright_invoke({"envelope": {
  "workspace_id": "ws_ID",
  "goal": "Build a ticket-triage workflow. Use one Agent if sufficient.",
  "operation": "build",
  "idempotency_key": "triage-v1"
}})
codexwright_read({"category": "proposals", "reference": "prop_ID"})
codexwright_apply({"request": {"proposal_id": "prop_ID", "idempotency_key": "apply-v1"}})
```

Read every diff page until `next_offset` is null before applying. Apply requires MCP form approval, or the local review dashboard when the host cannot show one:

```sh
codexwright review
```

Operations: `analyze`, `review`, `explain`, and `plan` inspect; `build`, `edit`, `migrate`, and `refactor` prepare scoped proposals; `auto` chooses. Follow-ups reuse `session_id` with a new idempotency key. `codexwright_status` inspects a run; `codexwright_recover` reconciles an interrupted run without replaying writes.

Tools: `codexwright_preflight`, `codexwright_register`, `codexwright_import`, `codexwright_login`, `codexwright_invoke`, `codexwright_read`, `codexwright_status`, `codexwright_verify`, `codexwright_recover`, `codexwright_apply` (apply only when exposed).

## Generated workflow

The output is a standalone Codex SDK package with library, `mas` CLI, and task-level MCP entrypoints. It does not import codexwright at runtime.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/mas run --input request.json
.venv/bin/mas status --run-id latest
.venv/bin/mas verify --run-id latest
.venv/bin/mas eval --dataset tests/eval.json --min-pass-rate 1.0
.venv/bin/mas analyze --report artifacts/eval.json
.venv/bin/mas trace --run-id latest --output trace.json
.venv/bin/mas cost --run-id latest
.venv/bin/mas serve
```

The scaffold also emits `Dockerfile`, `healthcheck.py`, and `.github/workflows/ci.yml`. `eval` checks deterministic assertions and can use project-local metrics declared in `workflow.extensions.json`; `trace` and `cost` are evidence, not a bill. See [Evaluation and operations](docs/evaluation-and-operations.md) and [Extensions](docs/extensions.md).

## Hosts

| Host | Integration |
| --- | --- |
| Codex | `adapters/codex` local plugin |
| Claude Code | `adapters/claude-code` session plugin |
| OpenCode V2 | `adapters/opencode` MCP config and instructions |
| Automation | Any stdio MCP client |

Adapters share one builder and do not replace the Codex SDK runtime or weaken approval. Current host commissioning status is in [the acceptance matrix](docs/mcp-0.4-acceptance.md#host-support-matrix).

## Status And Limits

0.5.0 passes 334 tests, one skipped test, and six example subtests; the built wheel and stdio MCP discovery pass. Not yet verified: real human approval/login on every host, live model edit cases, a real Docker build, and the first Linux/installed-wheel CI run. PyPI and marketplace packages are not published. Telemetry is opt-in and off by default ([Telemetry](docs/telemetry.md)).

Boundary: exact proposal, scope, revision, snapshot, and one-use human approval. Generated SDK state is private; checks and tools are OS-sandboxed; unknown outcomes are reconciled, never replayed. See [Implementation status](docs/implementation-status.md) and [Product positioning](docs/product-positioning.md).

## Documentation

| Guide | Contents |
| --- | --- |
| [Product positioning](docs/product-positioning.md) | Value, lifecycle, host integration, target output, scope |
| [Architecture blueprint](docs/codexwright-blueprint.md) | Boundaries, SDK mapping, contracts, lifecycle |
| [Docs index](docs/index.md) | All guides and migration material |
| [Migration](docs/codexwright-migration.md) | 0.5.0 identifiers, installation, state compatibility |
| [Evaluation and operations](docs/evaluation-and-operations.md) | Eval datasets, compare, analyze, trace, cost |
| [Extensions](docs/extensions.md) | Bounded metrics, deploy declarations, version negotiation |
| [Commissioning](docs/commissioning.md) | Manual host approval/login matrix |
| [Release](docs/release.md) | PyPI trusted-publishing checklist |

## Development

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e . pytest build
.venv/bin/pytest -q tests examples
.venv/bin/python scripts/export_schemas.py
.venv/bin/python -m build --wheel
```

Apache-2.0. See [LICENSE](LICENSE).
