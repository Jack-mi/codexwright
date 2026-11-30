---
name: codexwright-build
description: Build, edit, migrate, refactor or diagnose a Codex SDK workflow with codexwright. Covers exact proposal review, scoped application and recovery.
version: "0.5.0"
metadata:
  requires:
    bins: [codexwright]
    codexwright: ">=0.5.0"
    mcp_tools: [codexwright_preflight, codexwright_register, codexwright_import, codexwright_invoke, codexwright_read, codexwright_status, codexwright_apply, codexwright_verify, codexwright_recover]
---

# Codexwright Build

Use this phase for analyze, build, edit, migrate, refactor and diagnose. The
service owns architecture and Codex SDK execution; this skill only guides the
conversation. Load the entry `codexwright` skill for preflight, registration and
the shared approval rules.

## Analyze first

- Recover the actual flow from code, docs, images, diffs or traces before
  proposing a change. Unknown runtimes are inspected, not guessed.
- One Agent is the baseline. Add Agents only with a concrete reason and a stated
  comparison. Prefer Skills for procedures and tools or ordinary code for
  bounded deterministic work. Use the entry skill's capability recipes.
- An existing Codex SDK workflow is reused and edited in scope. Another Agent
  runtime is migrated or rebuilt on Codex SDK with explicit behavior-preservation
  criteria. No provider-neutral runtime exists.

## Invoke and review the exact proposal

1. Invoke with the registered `workspace_id`, a goal, an explicit lifecycle
   operation (`analyze`, `build`, `edit`, `migrate`, `refactor`, `diagnose`,
   `verify` or `auto`) and a stable `idempotency_key`. Reuse `session_id` for
   follow-ups; a new goal or material set needs a new key.
2. `invoke` never writes the target. Read the proposal with
   `codexwright_read` (`category="proposals"`, `reference=proposal_id`) and
   follow `next_offset` until every page is reviewed.
3. Explain the source runtime, proposed files, scope, tests and remaining gaps
   before asking for approval. A summary is not the diff; do not approve from a
   truncated page.

## Apply and recover

- Only `codexwright_apply` writes files. Its public request has exactly
  `proposal_id` and `idempotency_key`. Human form elicitation confirms every page
  and the final page; never invent or pre-confirm approval. If the host has no
  form approval, the user runs `codexwright review` in their own terminal.
- Keep candidate `verification` separate from the applied target result. Report
  real command receipts and unresolved items, not just operation status.
- Lost response: repeat the identical request with its original key. `running`
  means wait or read status. `outcome_unknown` means reconcile the original
  `run_id` with `codexwright_recover`; never regenerate or replay writes.
  Declined or expired reviews need a new key and fresh human approval.
- Do not commit, push, deploy, send externally or install target dependencies as
  a side effect of building.
