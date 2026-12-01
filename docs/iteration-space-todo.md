# Iteration Space TODO

Baseline: 2026-11-30, compared with `google/agents-cli` 1.16.x.

Priority rule: unblock real use first, then close lifecycle gaps, then grow the ecosystem.
Every lifecycle addition must still pass through the existing proposal / approval / verify boundary.

Status rule: `[x]` means the code is landed and covered by a local command or
test recorded in `implementation-status.md`. `[ ]` means the item needs a real
host, model quota, a CI push or a human release decision; each one carries its
own landing plan, command and acceptance check.

## P0 - Unblock real use

- [x] **Distribution and license**
  - [x] Add an explicit license and package metadata.
  - [x] Make the package buildable and inspectable as a wheel.
  - [x] Add a setup-only CLI: `codexwright setup`, `codexwright update`, `codexwright info`.
  - [x] Install the Skill into Codex / Claude Code / OpenCode user and project scopes.
  - [x] Register the stdio MCP server in the current Codex host and install the skill at `~/.codex/skills/codexwright/SKILL.md`; Claude Code / OpenCode were not detected.
  - [x] Add a Skill version check and a source/package skill sync test.
  - [x] Document the future `uvx --from codexwright codexwright setup` path without claiming a published release.
  - [x] Add a tag-triggered PyPI trusted-publishing workflow.
  - [ ] Publish the first release to PyPI. Needs the one-time trusted-publisher
    setup plus explicit release authorization; `0.5.0` stays unpublished until
    then. Plan:
    1. Follow `docs/release.md`: create the PyPI project, add the trusted
       publisher for `Jack-mi/codexwright` / `release.yml` / environment `pypi`.
    2. Run the pre-tag commands from `docs/release.md` on a clean tree; confirm
       the wheel contains `codexwright/skill/*/SKILL.md` and `LICENSE`.
    3. Tag `v0.5.0` and push only after the user approves publication.
    4. Check the PyPI page, then run
       `uvx --from codexwright codexwright setup --host codex` on a clean
       machine and record it in `implementation-status.md`.

- [x] **Human approval channel** (code)
  - [x] Add a local review dashboard for pending proposals and kept evidence.
  - [x] Require page-by-page review before approval.
  - [x] Bind approval to proposal hash, spec revision and workspace snapshot.
  - [x] Require a native OS confirmation dialog, not a model-clickable HTTP action.
  - [x] Keep MCP form elicitation as the host-native channel.
  - [ ] Commission one real approve and one real decline on Codex, Claude Code
    and OpenCode. This is a human UI check, not a protocol test. Plan per host:
    1. Run `python3 scripts/bootstrap.py`, then
       `~/.local/share/codexwright/venv/bin/codexwright setup --host <host>` and
       open a new host session so the ten tools load.
    2. Register a scratch repo, invoke one tiny change, read every diff page,
       approve once and confirm the native OS dialog appears.
    3. Invoke a second change, decline it, and confirm the target bytes are
       unchanged and `codexwright_status` retains the declined proposal.
    4. Fill the `docs/commissioning.md` matrix with host version, date, run ID
       and result.
    Acceptance: 3 hosts x (1 approve + 1 decline), declined target unchanged,
    no model-clickable approval path. A host failure becomes a recorded bug;
    the approval boundary is not weakened to make it pass.

- [x] **Edit reliability** (code)
  - [x] Diagnose pytest exit 4/5 as `pytest_usage_error` / `no_tests_collected`, not a generic failure.
  - [x] Add a 10-case edit regression matrix covering add, delete, rename, dependency, docs, no-tests, failing-test, out-of-scope, empty proposal and unknown-runtime routing.
  - [x] Add a live, opt-in harness for the same 10 cases against a real repository.
  - [ ] Run 10 live edit cases before adding new builder features. Plan:
    1. Smoke first with
       `CODEXWRIGHT_MODEL=<model> ~/.local/share/codexwright/venv/bin/python scripts/edit_regression.py --mode live --yes --case empty-proposal --max-tokens 40000 --output artifacts/edit-smoke.json`
       and confirm the harness itself works without spending a full run.
    2. Run the same command without `--case`, with `--max-tokens 120000` and
       `--output artifacts/edit-regression-live.json`.
    3. Keep the JSON report; 10/10 passes. Any failure is recorded as a
       proposal/spec defect, not hidden by loosening the case.
    Blocker: explicit model-quota authorization. No new builder feature lands
    before this run.

## P1 - Close lifecycle gaps

- [x] **Evaluation loop**
  - [x] Minimal `mas_eval`: dataset JSON, deterministic assertions, custom metric, threshold, compare.
  - [x] Bind eval results to the ArchitectureSpec revision.
  - [x] Add eval to generated CI so a failed case blocks.
  - [x] Deterministic failure clustering: `mas analyze --report <eval.json>` groups failed and errored cases by normalized error text.
  - [x] LLM-as-judge decision: no built-in model judge. A judge is a
    project-local `module:function` eval metric declared in
    `workflow.extensions.json` (see `docs/extensions.md`); add a blessed adapter
    only after a real eval shows the custom hook is insufficient.

- [x] **Observability and cost**
  - [x] Opt-in OTEL span/metric export from run events and usage.
  - [x] Cost estimate view with tokens, turns and elapsed time.
  - [x] Document that counters are not a bill.

- [ ] **Deployable scaffold and CI**
  - [x] Generate Dockerfile, CI workflow and health check for standalone workflows.
  - [x] Keep HTTP/worker/plugin delivery optional.
  - [ ] Verify `docker build` and CI re-run of verify/eval. Plan:
    1. Generate a project with `mas` and run
       `docker build -t codexwright-generated .` plus
       `docker run --rm codexwright-generated python healthcheck.py`.
    2. Seed one failing eval case and confirm the generated CI (and a local
       `mas eval`) exits non-zero, then remove it.
    3. Record image digest, healthcheck output and both CI outcomes in
       `docs/acceptance-evidence/`.
    Local Docker is unavailable on this machine; the `generated-docker` CI job
    runs `scripts/docker_check.py` on the first push, so the build is verified
    there instead of locally.

- [x] **Docs and migration**
  - [x] Static docs site with `llms.txt`.
  - [x] Migration guides for CrewAI, LangGraph and Claude Agent SDK.
  - [x] One executable golden case per guide.

- [ ] **Platform and host matrix**
  - [x] Linux CI workflow and installed-wheel check script.
  - [x] Same-fixture preflight/register/apply matrix for Codex, Claude Code and OpenCode.
  - [ ] First Linux CI run and installed-wheel job pass on GitHub Actions.
    `installed-wheel`, `generated-docker`, and both macOS suites passed in run
    `46433358733` (2026-12-01). Ubuntu failed because its `bwrap` path did not
    preserve interpreter symlinks, explicit executable files, or the isolated
    relay socket. Those paths were fixed locally; the new run still has to pass.
    The Pages failure was repository configuration, not code: GitHub Pages is
    now enabled for `https://jack-mi.github.io/codexwright/`, and run
    `46557645334` completed successfully.
  - [ ] Real host UI approval/login commissioning remains manual; see the P0
    commissioning plan above.

## P2 - Grow the ecosystem

- [x] Split the single Skill into workflow / build / eval / deploy / observe
  phases with `requires` metadata. `codexwright setup|update` installs all five
  plus the entry Skill's `references/` files; `codexwright info` checks every
  packaged file. Source, package and both adapter copies stay byte-identical
  (`tests/test_skill_sync.py`).
- [x] Add bounded extension points for target runtime, deploy target and eval
  metric; never bypass apply. `workflow.extensions.json` allows only
  `target_runtime=codex_sdk`, declaration-only deploy targets and project-local
  `module:function` metrics; unknown keys, symlinks and escaping paths are
  rejected.
- [x] Add a capability recipe catalog for Agent vs Skill vs tool vs ordinary
  code (`docs/capability-recipes.md`, packaged as
  `src/codexwright/references/recipes.md` and linked from the entry Skill).
- [x] Add `codexwright update` and generated-project version negotiation.
  Scaffolds write `workflow.build.json` with the builder version and spec
  schema; `mas info` reports it, and `run()` refuses an unknown target runtime.
- [x] Add opt-out anonymous usage signals; default off. `CODEXWRIGHT_TELEMETRY=1`
  enables a local JSONL file and an optional endpoint; events carry no prompts,
  file contents or absolute paths, and failures are swallowed.

## Do not copy

- Provider-neutral Agent runtime abstraction.
- Hosted deployment or multi-tenant control plane before local adoption is proven.
- Mandatory multi-Agent templates.
- Telemetry on by default.
- ADK / Google Cloud runtime dependencies.
