---
name: codexwright-eval
description: Evaluate a generated Codex SDK workflow with codexwright. Covers the eval dataset schema, mas eval, mas compare, thresholds, generated CI and current limits.
version: "0.5.0"
metadata:
  requires:
    bins: [codexwright]
    codexwright: ">=0.5.0"
    mcp_tools: [codexwright_invoke, codexwright_read, codexwright_status]
---

# Codexwright Eval

Use this phase after a change exists, or when the user asks for evaluation and
regression evidence. The generated workflow owns the eval runner; the builder
helps define cases and interpret reports.

## Dataset

Put `tests/eval.json` in the generated workflow:

```json
{
  "schema_version": "1.0",
  "name": "ticket-triage",
  "cases": [
    {
      "id": "urgent",
      "input": {"ticket": "prod is down"},
      "assertions": [
        {"field": "priority", "operator": "equals", "value": "P0"}
      ]
    }
  ]
}
```

Each case input must match the workflow's `inputs_schema`. Supported assertion
operators are `equals`, `input_equals` (an `input.*` reference with optional
`identity`/`upper`/`lower`/`strip` transforms), `nonempty` and `contains`.
Invalid datasets fail before model work. Cases run in isolated checkpoints under
`<state-dir>/eval/<eval-run>/`.

## Run and compare

```sh
mas eval --dataset tests/eval.json --min-pass-rate 1.0
mas compare --old artifacts/eval_old.json --new artifacts/eval_new.json
mas analyze --report artifacts/eval_new.json
```

- `eval` exits 0 only when the pass rate meets `--min-pass-rate` and no case
  errored; otherwise 1.
- `compare` exits 0 for a comparable non-regression, 1 for a regression or new
  failing case, and 2 when the reports come from different ArchitectureSpec
  hashes.
- `analyze` clusters failed and errored cases by normalized error text. It is
  deterministic; it is not a semantic judge.
- Reports bind the spec revision/hash, dataset hash and per-case status, tokens,
  turns and duration. Keep the dataset and reports as review evidence.

Generated CI runs `pytest` when `tests/` exists, `mas eval` when
`tests/eval.json` exists, then `healthcheck.py`. Report the actual commands and
thresholds; a CI file existing is not proof that it passed.

## Limits

There is no built-in LLM-as-judge or prompt optimization. An LLM judge is a
project-local custom metric declared through the generated workflow's
extensions, and `mas analyze` provides deterministic failure clustering. Eval
runs execute the real workflow and consume model quota.
