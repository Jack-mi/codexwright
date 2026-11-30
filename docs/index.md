---
title: codexwright
---

<style>
  :root {
    --ink: #161a1d;
    --muted: #5c6670;
    --line: #d8ddd4;
    --accent: #0b6b57;
    --paper: #f6f4ec;
  }
  html { background: var(--paper); }
  body {
    max-width: 46rem;
    margin: 0 auto;
    padding: 3.5rem 1.25rem 5rem;
    color: var(--ink);
    font: 16px/1.65 ui-sans-serif, system-ui, -apple-system, sans-serif;
  }
  h1 { margin: 0 0 0.35rem; font-size: 2.5rem; letter-spacing: -0.035em; }
  h2 {
    margin-top: 2.4rem;
    font-size: 1.05rem;
    letter-spacing: 0.02em;
    text-transform: uppercase;
    color: var(--muted);
  }
  p { margin: 0.8rem 0; }
  .lede { font-size: 1.2rem; max-width: 38rem; }
  .note {
    padding: 0.9rem 1rem;
    border-left: 3px solid var(--accent);
    background: #fff;
  }
  ul { padding-left: 1.1rem; }
  li { margin: 0.35rem 0; }
  a { color: var(--accent); text-decoration-thickness: 1px; text-underline-offset: 2px; }
  code { font-size: 0.92em; }
  footer {
    margin-top: 3rem;
    padding-top: 1rem;
    border-top: 1px solid var(--line);
    color: var(--muted);
    font-size: 0.9rem;
  }
</style>

# codexwright

Build the workflow. Keep your coding agent.

codexwright is a Skill-guided MCP service that helps an existing coding agent
design, build, migrate, edit, diagnose, and verify agentic workflows on the
Codex SDK. It produces an exact proposal for review; only a human-approved
`apply` writes the target files.

<div class="note">
<strong>One target runtime.</strong> The builder and the generated workflow both
target the Codex SDK. codexwright is not a provider-neutral runtime, a hosted
multi-agent platform, or an autonomous publisher.
</div>

## Start here

- [Product positioning](product-positioning.md): the one-sentence definition,
  three layers, and non-goals.
- [Architecture blueprint](codexwright-blueprint.md): IntakeEnvelope,
  ArchitectureSpec, operations, and runtime rules.
- [Implementation status](implementation-status.md): what is built and which
  evidence is current.

## Migrate a workflow

- [CrewAI](migrations/crewai.md): preserve the crew's input/output and triage
  contract.
- [LangGraph](migrations/langgraph.md): preserve graph state and transition
  behavior.
- [Claude Agent SDK](migrations/claude-agent-sdk.md): preserve the
  message/result contract.

## Evaluate and operate

- [Evaluation and operations](evaluation-and-operations.md): eval datasets,
  thresholds, compare, OTLP trace export and cost reporting.
- [Extensions](extensions.md): bounded eval metrics, deploy declarations and
  generated-project version negotiation.
- [Telemetry](telemetry.md): opt-in local usage signals, off by default.

## Design and release

- [Capability recipes](capability-recipes.md): choose an Agent, Skill, tool or
  ordinary code without defaulting to multi-agent templates.
- [Release checklist](release.md): PyPI trusted publishing and post-release
  checks.
- [Host commissioning](commissioning.md): the manual Codex / Claude Code /
  OpenCode approval and login matrix.

Each guide has an executable golden case under `examples/migrations/`.

## Interfaces

- [Codexwright Skill](https://github.com/Jack-mi/codexwright/blob/main/skills/codexwright/SKILL.md):
  host guidance for preflight, invoke, review, and apply.
- [MCP tool surface](https://github.com/Jack-mi/codexwright#call-it-through-mcp):
  the ten `codexwright_*` tools and the approval boundary.

<footer>Apache-2.0. Current release: 0.5.0. No hosted deployment or PyPI release is implied.</footer>
