# Iteration Space TODO

Baseline: 2026-11-30, compared with `google/agents-cli` 1.16.x.

Priority rule: unblock real use first, then close lifecycle gaps, then grow the ecosystem.
Every lifecycle addition must still pass through the existing proposal / approval / verify boundary.

## P0 - Unblock real use

- [x] **Distribution and license**
  - [x] Add an explicit license and package metadata.
  - [x] Make the package buildable and inspectable as a wheel.
  - [x] Add a setup-only CLI: `codexwright setup`, `codexwright update`, `codexwright info`.
  - [x] Install the Skill into Codex / Claude Code / OpenCode user and project scopes.
  - [x] Register the stdio MCP server in the current Codex host and install the Skill at `~/.codex/skills/codexwright/SKILL.md`; Claude Code / OpenCode were not detected.
  - [x] Add a Skill version check and a source/package skill sync test.
  - [x] Document the future `uvx --from codexwright codexwright setup` path without claiming a published release.
  - [x] Add a tag-triggered PyPI trusted-publishing workflow (publishing still needs PyPI setup).

- [ ] **Human approval channel**
  - [x] Add a local review dashboard for pending proposals and kept evidence.
  - [x] Require page-by-page review before approval.
  - [x] Bind approval to proposal hash, spec revision and workspace snapshot.
  - [x] Require a native OS confirmation dialog, not a model-clickable HTTP action.
  - [x] Keep MCP form elicitation as the host-native channel.
  - [ ] Commission one real approve and one real decline on Codex, Claude Code and OpenCode.

- [ ] **Edit reliability**
  - [x] Diagnose pytest exit 4/5 as `pytest_usage_error` / `no_tests_collected`, not a generic failure.
  - [x] Add a 10-case edit regression matrix covering add, delete, rename, dependency, docs, no-tests, failing-test, out-of-scope, empty proposal and unknown-runtime routing.
  - [x] Add a live, opt-in harness for the same 10 cases against a real repository.
  - [ ] Run 10 live edit cases before adding new builder features.
    Command: `CODEXWRIGHT_MODEL=<model> ~/.local/share/codexwright/venv/bin/python scripts/edit_regression.py --mode live --yes --max-tokens 120000`
    Smoke one case first with `--case empty-proposal`.

## P1 - Close lifecycle gaps

- [ ] **Evaluation loop**
  - [x] Minimal `mas_eval`: dataset JSON, deterministic assertions, custom metric, threshold, compare.
  - [x] Bind eval results to the ArchitectureSpec revision.
  - [x] Add eval to generated CI so a failed case blocks.
  - [ ] Later: LLM-as-judge and failure clustering.

- [x] **Observability and cost**
  - [x] Opt-in OTEL span/metric export from run events and usage.
  - [x] Cost estimate view with tokens, turns and elapsed time.
  - [x] Document that counters are not a bill.

- [ ] **Deployable scaffold and CI**
  - [x] Generate Dockerfile, CI workflow and health check for standalone workflows.
  - [x] Keep HTTP/worker/plugin delivery optional.
  - [ ] Verify `docker build` and CI re-run of verify/eval.

- [x] **Docs and migration**
  - [x] Static docs site with `llms.txt`.
  - [x] Migration guides for CrewAI, LangGraph and Claude Agent SDK.
  - [x] One executable golden case per guide.

- [ ] **Platform and host matrix**
  - [x] Linux CI workflow and installed-wheel check script.
  - [x] Same-fixture preflight/register/apply matrix for Codex, Claude Code and OpenCode.
  - [ ] First Linux CI run and installed-wheel job pass on GitHub Actions.
  - [ ] Real host UI approval/login commissioning remains manual.

## P2 - Grow the ecosystem

- [ ] Split the single Skill into workflow / build / eval / deploy / observe phases with `requires` metadata.
- [ ] Add bounded extension points for target runtime, deploy target and eval metric; never bypass apply.
- [ ] Add a capability recipe catalog for Agent vs Skill vs tool vs ordinary code.
- [ ] Add `codexwright update` and generated-project version negotiation.
- [ ] Add opt-out anonymous usage signals; default off.

## Do not copy

- Provider-neutral Agent runtime abstraction.
- Hosted deployment or multi-tenant control plane before local adoption is proven.
- Mandatory multi-Agent templates.
- Telemetry on by default.
- ADK / Google Cloud runtime dependencies.
