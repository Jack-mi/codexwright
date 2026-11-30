# Host Commissioning Checklist

Protocol tests and injected approval callbacks do not prove a real host UI.
Record actual results here or in the release evidence; do not prefill them.

## Common prerequisites

- Install the private builder: `python3 scripts/bootstrap.py`.
- Install every Skill: `codexwright setup --host <codex|claude|opencode>`.
- Point the host at the private interpreter:
  `~/.local/share/codexwright/venv/bin/python -m codexwright.mcp_server`.
- Enable apply exposure with `CODEXWRIGHT_ALLOW_APPLY=1`.

## Per-host matrix

| Check | Codex | Claude Code | OpenCode |
| --- | --- | --- | --- |
| Host version | | | |
| Skill discovered | | | |
| MCP tools listed (10) | | | |
| `codexwright_preflight` | | | |
| `codexwright_register` | | | |
| `codexwright_invoke` analyze | | | |
| Proposal pages read | | | |
| Real Approve click | | | |
| Real Decline click | | | |
| Target unchanged after decline | | | |
| Local review native dialog | | | |
| Login/URL elicitation | | | |

## Local review dialog

1. Prepare a proposal and start `codexwright review` in your own terminal.
2. Open the printed `127.0.0.1` URL and page through the diff.
3. Approve once and confirm the native OS dialog appears.
4. Repeat and cancel; the target must stay unchanged.
5. Never paste the review token into model chat.

## Evidence

For each completed row, record the host version, date, run ID, and the observed
result. A green protocol test is not a substitute for a real human click.
