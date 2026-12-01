# codexwright X / Hacker News drafts

Based on local `main` at `53f59dc` (`0.5.0`), reviewed on 2026-12-01.
These are drafts only; nothing has been posted.

## Product-logic infographic

![codexwright product logic](codexwright-product-logic.png)

Attach `codexwright-product-logic.png` to X1. The same image appears near the top
of the README for Hacker News visitors. It explains MAS without implying that
every workflow needs multiple Agents.

Suggested social alt text:

> Diagram showing goals, code, diagrams, and failing traces flowing into
> codexwright for single-Agent-first design, exact-diff human review, and
> verification, then producing a standalone Codex SDK workflow with library,
> CLI, and task-level MCP interfaces.

## Positioning

Core message:

> Build the workflow. Keep your coding agent.

codexwright is a workflow engineering assistant for Codex SDK, not a fixed
multi-agent team generator. Its strongest differentiators are:

- Start from a goal, existing code, documents, images, diffs, or failing traces.
- Prefer one Agent; add Skills, tools, or Agents only when justified.
- Review an exact proposal before `apply` can write target files.
- Produce a standalone Codex SDK workflow with `mas eval`, `mas compare`, `mas analyze`, `mas trace` (OTLP), `mas cost`, and Docker/CI scaffolds.
- Install 5 lifecycle Skills (`codexwright`, `codexwright-build`, `codexwright-eval`, `codexwright-deploy`, `codexwright-observe`) via a setup-only CLI (`codexwright setup|update|info|review`), while keeping builder lifecycle operations MCP-only (`invoke` stages a proposal, `apply` requires exact-diff human approval) across Codex, Claude Code, and OpenCode.

Open-source under **Apache-2.0** (`LICENSE`), with static documentation at
`https://jack-mi.github.io/codexwright/`. Do not call it production-proven,
PyPI-published, or hosted. Human UI commissioning across all 3 hosts and the 10
live edit quota runs remain documented as open items in `docs/commissioning.md`
and `docs/implementation-status.md`.

## X series

Post these separately rather than all at once. Each stands alone; the launch,
standalone-output, and feedback posts are the best starting set.

### X1 - Launch

Attach `codexwright-product-logic.png`.

```text
I open-sourced codexwright 0.5.0 (Apache-2.0) 🚀 Engineer Codex SDK workflows from the coding agent you already use.

Goals, code, or traces -> Codex SDK workflows. Single-Agent first; multi-Agent when justified. Exact diffs, human approval, verification ✅

Docs: https://jack-mi.github.io/codexwright/
Repo: https://github.com/Jack-mi/codexwright
```

### X2 - The agents-cli mental model

```text
What Google's agents-cli is to ADK, codexwright is to the OpenAI Codex SDK—plus an approval-gated MCP build service and single-agent-first verification.

5 lifecycle Skills (codexwright + build/eval/deploy/observe) guide Codex, Claude Code, or OpenCode through exact-diff proposals before writing a single file.

https://github.com/Jack-mi/codexwright
```

### X3 - Single-Agent first

```text
🤖 Multi-agent should be justified architecture, not the default template.

🧠 codexwright starts with one Agent. It adds Skills, tools, or more Agents only when the task needs them, and asks for a baseline comparison before adding complexity.

https://github.com/Jack-mi/codexwright
```

### X4 - Approval boundary

```text
🛠️ Agent builders often stop at scaffolding.

codexwright separates:
- 🔎 invoke: analyze and stage a proposal
- 📖 read: inspect the exact diff
- ✅ apply: write after approval
- 🧪 verify: check the applied result

A model saying "done" is not the acceptance gate 🚫
```

### X5 - Improve or migrate an existing system

```text
🔧 You shouldn't have to rebuild your agent system just to improve it.

📦 codexwright starts from existing code, a diff, a trace, or a failed test. Existing Codex SDK systems are edited in scope; CrewAI, LangGraph, and Claude Agent SDK pipelines are migrated with explicit behavior criteria.
```

### X6 - Standalone output + deterministic ops

```text
📦 What does codexwright produce?

🧩 A standalone Codex SDK package (library, `mas` CLI, task-level MCP, Docker + CI scaffold) with zero runtime dependency on codexwright.

Includes `mas eval`, `mas compare`, `mas analyze` (deterministic failure clustering), `mas trace` (OTLP), and `mas cost`.

https://jack-mi.github.io/codexwright/
```

### X7 - Keep your host (setup-only CLI + MCP builder)

```text
💻 Keep the coding agent you already use.

🔌 `codexwright setup|update|info|review` installs 5 lifecycle Skills across Codex, Claude Code, and OpenCode and serves local diff review. All builder operations stay MCP-only (`invoke` vs human-approved `apply`).
```

### X8 - Controls outside the model

```text
🛡️ Agent workflow controls belong outside the model.

⚙️ codexwright uses typed work packets, scoped tools, budgets, retries, snapshots, one-use approvals, and verification. Failed, partial, blocked, and unknown outcomes stay visible.
```

### X9 - Transparent 0.5.0 release status

```text
🚀 codexwright 0.5.0 is out under Apache-2.0.

✅ 334+ passing tests + 6 example subtests; Docker scaffold & installed-wheel checks passing in GitHub Actions CI; static docs live.

⚠️ Honest limits: PyPI is not published yet, and manual UI commissioning across all 3 hosts + live 10-case edit quota runs remain open (tracked in docs/commissioning.md).

https://github.com/Jack-mi/codexwright
```

### X10 - Feedback

```text
🤔 What is the most painful part of building agent workflows today?

1. Choosing single-Agent vs multi-Agent architecture
2. Integrating tools and Skills safely
3. Migrating brittle graphs/crews without losing behavior
4. Running deterministic evals and failure analysis

I'm building codexwright around these problems:
https://github.com/Jack-mi/codexwright
```

## Hacker News

Use one Show HN submission, not a sequence of near-duplicate launches. The
alternative titles are options for the same submission, not separate posts.

### Recommended title

```text
Show HN: Codexwright, an approval-gated Codex SDK workflow builder
```

URL:

```text
https://github.com/Jack-mi/codexwright
```

### Alternative titles

```text
Show HN: Codexwright, single-Agent-first workflow engineering for Codex SDK
Show HN: Codexwright, build and verify Agent workflows from your coding agent
```

### First comment

```text
Hi HN - I built codexwright (Apache-2.0) because I wanted an engineering layer for OpenAI Codex SDK workflows without adopting another heavyweight multi-agent runtime. A quick mental model: what Google's agents-cli is to ADK, codexwright is to the OpenAI Codex SDK—plus an approval-gated MCP build service and single-agent-first verification.

It accepts a goal, existing code, documents/images, a diff, or a failing trace. It chooses one Agent by default, adds Skills/tools/Agents only when justified, and stages an exact proposal. Nothing writes to the target until the proposal is reviewed and approved.

The output is a standalone Codex SDK package (library, `mas` CLI, task-level MCP, Dockerfile, healthcheck, and GitHub Actions CI) with zero runtime dependency on codexwright. Generated workflows include `mas eval`, `mas compare`, `mas analyze` (deterministic failure clustering), `mas trace` (opt-in OTLP), and `mas cost` (`not_a_bill: true`).

A small setup-only CLI (`codexwright setup|update|info|review`) installs 5 lifecycle Skills (`codexwright`, `codexwright-build`, `codexwright-eval`, `codexwright-deploy`, `codexwright-observe`) across Codex, Claude Code, and OpenCode and runs a local diff-review dashboard when a host lacks MCP form elicitation. Builder lifecycle operations stay MCP-only (`invoke` stages a proposal, `apply` requires exact-diff human approval).

Current 0.5.0 status: 334+ passing tests + 6 example subtests, static 10/10 edit regression, host matrix checks, and Docker scaffold + installed-wheel checks passing in GitHub Actions CI. Docs and migration guides (CrewAI, LangGraph, Claude Agent SDK) are at https://jack-mi.github.io/codexwright/.

Honest limits: PyPI publication is not live yet, and manual human UI commissioning across all three hosts plus live 10-case model-quota edit runs remain open (documented in `docs/commissioning.md`). No built-in LLM-as-judge is bundled—custom metrics live in project code via `workflow.extensions.json`.

I would especially like feedback on the approval/verification model and whether the generated workflow boundary makes sense.
```

### Short answers for likely comments

**How does this compare to Google's `agents-cli`?**

```text
What Google's agents-cli is to ADK, codexwright is to the OpenAI Codex SDK—plus an approval-gated MCP build service and single-agent-first verification. Both install lifecycle Skills (`build`, `eval`, `deploy`, `observe`) into your coding agent, but codexwright backs those Skills with a stateful stdio MCP server that enforces single-Agent baselines, paged diff review, snapshot locks, and one-use human approval before writing target files.
```

**Why not just prompt Codex to build the workflow?**

```text
You still use Codex for construction. codexwright adds a persistent architecture contract, lifecycle operations, exact staged diffs, one-use approval, scoped application, and verification evidence around that work. It is aimed at repeated construction and evolution, not replacing the model with templates.
```

**Why is single-Agent-first a feature?**

```text
Extra Agents add handoffs, context, cost, and failure modes. Sometimes independent contexts or verification justify them; often they do not. codexwright makes one Agent the baseline and requires a concrete reason and comparison before adding more.
```

**Does Claude Code or OpenCode replace the Codex runtime?**

```text
No. They are alternative hosts for invoking the same builder. The current builder and generated target workflow both use Codex SDK. Host flexibility is not a provider-neutral runtime abstraction.
```

**Is this a no-code workflow builder?**

```text
No. It is a coding-agent-accessible engineering tool that produces a real Python/Codex SDK project. The point is not to hide code; it is to make architecture, changes, approval, and verification explicit.
```

**Why does `codexwright` have a CLI if builder operations are MCP-only?**

```text
`codexwright setup|update|info|review` only installs the 5 lifecycle Skills (`codexwright`, `codexwright-build`, `codexwright-eval`, `codexwright-deploy`, `codexwright-observe`) into Codex/Claude Code/OpenCode and opens the local 127.0.0.1 diff-review dialog when a host lacks MCP form approval. Staging proposals (`invoke`) and writing approved diffs (`apply`) only happen through the MCP server so there is no unreviewed CLI write bypass.
```

## Before posting

- Recheck the README if installation, licensing, platform support, or release status changes.
- Post X1 first; use X2 (`agents-cli` framing) and X3-X8 as standalone follow-ups, then X9/X10 when status and feedback threads make sense.
- On HN, answer technical questions directly and keep failures and limits visible.
- Do not use the historical single-run latency/token measurements as a general benchmark.
