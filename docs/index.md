---
title: codexwright
---

<meta name="description" content="codexwright is an Apache-2.0 Skill-guided MCP service for building, migrating, evaluating, and evolving standalone Codex SDK agentic workflows inside Codex, Claude Code, OpenCode, or any MCP client with human-approved diffs.">
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "SoftwareSourceCode",
  "name": "codexwright",
  "version": "0.5.0",
  "description": "Skill-guided local MCP architect and builder for designing, migrating, evaluating, and evolving standalone agentic workflows on the Codex SDK with exact human-approved diffs.",
  "license": "https://www.apache.org/licenses/LICENSE-2.0",
  "programmingLanguage": "Python",
  "runtimePlatform": "Codex SDK",
  "codeRepository": "https://github.com/Jack-mi/codexwright",
  "url": "https://jack-mi.github.io/codexwright/"
}
</script>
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
  h3 { margin: 1.25rem 0 0.35rem; font-size: 1rem; }
  p { margin: 0.8rem 0; }
  .lede { font-size: 1.2rem; max-width: 38rem; }
  .note {
    padding: 0.9rem 1rem;
    border-left: 3px solid var(--accent);
    background: #fff;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 1rem 0;
    font-size: 0.92rem;
    background: #fff;
  }
  th, td {
    padding: 0.55rem 0.65rem;
    border: 1px solid var(--line);
    text-align: left;
    vertical-align: top;
  }
  th { background: #eef1ea; font-weight: 600; }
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

## When to use codexwright

| Approach | Target runtime | Host workflow | Architecture posture | Write / change gate | Evaluation & ops |
| --- | --- | --- | --- | --- | --- |
| Hand-written Codex SDK | Codex SDK | Any editor or coding agent, manual wiring | Manual per repository | Direct file edits and repo tests | Custom scripts per project |
| LangGraph / CrewAI | Framework graph or crew runtime | Python SDK and framework CLI | Multi-node graphs or multi-role crews by default | Direct code edits | Framework or external SaaS tracing and evals |
| Google agents-cli (ADK) | Google ADK / Vertex AI Agent Engine | Standalone scaffold CLI + Agent Skills | ADK agent templates and Cloud harness | CLI scaffolding and direct edits | ADK eval, OTel, Vertex deploy scaffold |
| codexwright (Codex SDK) | Standalone Codex SDK package (no builder runtime dep) | Inside Codex, Claude Code, OpenCode, or stdio MCP | Single-Agent-first (`ArchitectureSpec`: Agent, Skill, tool, or code) | Staged `invoke` diff + page-by-page human-approved `apply` | Built-in `mas eval`, `compare`, `analyze`, OTLP `trace`, `cost`, Docker + CI |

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
- [MCP tool surface](https://github.com/Jack-mi/codexwright#use):
  the ten `codexwright_*` tools and the approval boundary.
- [LLM index (`llms.txt`)](llms.txt):
  machine-readable documentation index for agents and crawlers.
- [Changelog](https://github.com/Jack-mi/codexwright/blob/main/CHANGELOG.md):
  version 0.5.0 summary and 0.2.0-0.4.1 release history.

## FAQ

### Is codexwright an agent runtime?
No. `codexwright` is a build-time architecture and construction service (Skills + local stdio MCP). Generated workflows execute directly on the Codex SDK with their own library, `mas` CLI, and task-level MCP server, and never import `codexwright` at runtime.

### How does codexwright compare to Google's `agents-cli`?
Google's `agents-cli` scaffolds and operates agents targeting Google ADK and Vertex AI. `codexwright` targets the Codex SDK, runs inside your existing coding agent over stdio MCP, enforces a single-Agent-first `ArchitectureSpec`, and gates every target write behind page-by-page human diff approval.

### Does using Claude Code or OpenCode replace the Codex SDK runtime?
No. Host adapters in Codex, Claude Code, OpenCode, or any stdio MCP client only load the Skills and invoke the `codexwright_*` MCP tools. Both the shared builder service and the generated workflow run on the Codex SDK.

### When should I migrate from CrewAI or LangGraph?
Migrate when your workflow's value is captured by an observable input/output contract and you want Codex SDK execution, OS-sandboxed tools, and deterministic verification without maintaining a separate crew or graph runtime. Start with the [CrewAI](migrations/crewai.md), [LangGraph](migrations/langgraph.md), or [Claude Agent SDK](migrations/claude-agent-sdk.md) migration guides.

<footer>Apache-2.0. Current release: 0.5.0. No hosted deployment or PyPI release is implied.</footer>
