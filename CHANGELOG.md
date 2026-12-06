# Changelog

All notable changes to `codexwright` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). `0.5.0` is prepared in source and verified locally; PyPI publication and live human UI commissioning across every host remain pending.

## [0.6.0] - 2026-12-06

### Added

- Failure-signature stop rule in the generated workflow template: volatile values are normalized, a repeated signature ends a packet early with `stop_reason`, attempts accumulate across resume, and blocked packets record `blocked_by` plus `root_cause`.
- `verification.adversarial_classes` in `ArchitectureSpec` with nine trigger-mapped classes; the verification report declares each one, and an independent review must cover every declared class with evidence or a not-applicable reason.
- Runtime model catalog check: a declared `agent.model` outside the catalog fails the operation with `model_unavailable` instead of falling back to another model.
- Abandoned-run recovery: a `running` run whose owner process is gone is marked abandoned and reconciled instead of refused.
- Documented source headers on the harness, recipe and operations docs, enforced by `tests/test_doc_sources.py`.

### Changed

- Generated checkpoints carry `attempts`, `failure_signatures`, `stop_reason`, `blocked_by` and `root_cause`; older checkpoints still resume and verify.
- Architecture and recipe references state the multi-agent criterion, why parallel write agents stay rejected, and that verification depth is independent of model power.
- Version metadata, Skills, manifests, README and published docs move to `0.6.0`; the overview graphic reflects the new verification guarantees.

### Compatibility

- The generated template changed, so candidates prepared under `0.5.0` for `new` or `migrate` targets fail the host structure check and must be prepared again.

## [0.5.0] - 2026-11-30

### Added

- Apache-2.0 `LICENSE`, PyPI-ready `pyproject.toml` metadata, and a tag-triggered PyPI trusted-publishing workflow (not yet published to PyPI).
- Setup-only `codexwright` CLI (`setup`, `update`, `info`, `review`) for installing Skills into Codex, Claude Code, and OpenCode user/project scopes and serving the local page-by-page diff review dashboard with native OS confirmation.
- Five lifecycle Agent Skills (`codexwright`, `codexwright-build`, `codexwright-eval`, `codexwright-deploy`, `codexwright-observe`) with version and requirement metadata, kept byte-identical across source, wheel, and host adapters.
- Generated workflow evaluation and operations commands: `mas eval`, `mas compare`, `mas analyze` (deterministic failure clustering), `mas trace` (OTLP/JSON or HTTP export), `mas cost`, and `mas info`.
- Strict `workflow.extensions.json` schema (`target_runtime=codex_sdk`, project-local `module:function` eval metrics, declaration-only deploy targets) and `workflow.build.json` builder/runtime version negotiation.
- Opt-in usage telemetry (`CODEXWRIGHT_TELEMETRY=1`), off by default, recording allowlisted operational fields only without prompts, file contents, or absolute paths.
- Container and CI scaffold for generated workflows (`Dockerfile`, `.dockerignore`, `healthcheck.py`, `.github/workflows/ci.yml`).
- Generated runtime support for bounded read-only iteration with compaction reconciliation and configured native TOML subagents.
- Migration guides and executable golden cases for CrewAI, LangGraph, and Claude Agent SDK, plus GitHub Pages documentation (`docs/index.md`) and `llms.txt` indexes.

### Changed

- Renamed the distribution, Python package, plugin manifests, Skills, MCP server/tools/resources (`codexwright_*`, `codexwright://`), and host configurations from `build-mas` to `codexwright`, retaining legacy state-directory and `BUILD_MAS_HOME` fallbacks.
- Classified `pytest` exit codes 4 and 5 explicitly (`pytest_usage_error` and `no_tests_collected`) and added a 10-case edit regression matrix with static and opt-in live modes.

## [0.4.1] - 2026-11-09

### Added

- Indexed input material storage with content hashes, private file permissions, and bounded model-facing text previews.
- Paged `results` category in `read` for inspecting operation conclusions, checks, usage, and verification receipts.
- Early workspace scope validation during registration and preflight, plus separated request-progress notifications and stream token-usage accounting.

## [0.4.0] - 2026-11-09

### Changed

- Hardened MCP tool contracts with required `idempotency_key` on `invoke` and `apply`, bounded 16 KiB response summaries, and `events` pagination.
- Bound `apply` review to frozen proposal hash, spec revision, workspace snapshot, and sequential diff pagination with SDK-sealed multi-round confirmation.
- Scoped URL login attempts with a 300-second expiry, single-attempt enforcement, and connection-close cleanup.

## [0.3.0] - 2026-11-09

### Changed

- Retired the legacy lifecycle builder CLI and moved Codex, Claude Code, and OpenCode host adapters to the shared `mcp_server` stdio entrypoint.
- Added MCP tools for workspace registration, selected attachment import, user-only URL login, and interrupted-run recovery, gating `apply` on human form elicitation.

## [0.2.0] - 2026-11-09

### Added

- Initial Codex SDK workflow builder core with `IntakeEnvelope`, versioned `ArchitectureSpec`, `OperationRouter`, private staging, and single-Agent-first architecture selection.
- Standalone generated Codex SDK packages exposing library, `mas` CLI, and task-level MCP entrypoints with OS-sandboxed tools and a loopback CONNECT relay.
