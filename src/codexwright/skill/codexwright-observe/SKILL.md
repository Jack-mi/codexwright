---
name: codexwright-observe
description: Observe a generated Codex SDK workflow with codexwright. Covers mas trace, mas cost, OTLP export and what usage does not measure.
version: "0.5.0"
metadata:
  requires:
    bins: [codexwright]
    codexwright: ">=0.5.0"
    mcp_tools: [codexwright_status, codexwright_read]
---

# Codexwright Observe

Use this phase when the user asks what a workflow did or what it cost. Evidence
comes from the generated workflow and retained runs; there is no hosted
observability backend.

## Trace

```sh
mas trace --run-id latest --output trace.json
mas trace --run-id latest --endpoint http://collector:4318/v1/traces
```

`trace` emits an OTLP/JSON document with a root `workflow.run` span and one span
per packet, including status, thread/turn IDs and packet tokens. Export is
opt-in. There is no background exporter, metrics pipeline or retry queue.

## Cost

```sh
mas cost --run-id latest --input-price-per-m 1 --output-price-per-m 2
```

`cost` reports tokens, turns and elapsed time, plus an optional price estimate.
It always sets `not_a_bill: true`. Native descendant usage and unmeasured turns
are reported as unmeasured, not guessed.

## Reading the numbers

- Distinguish SDK turns, observed inference calls, input/cached/uncached/output
  tokens and unmeasured turns.
- Token totals are not a bill, a price quote or a whole-tree budget.
- Use `codexwright_status` and `codexwright_read` for builder-side run evidence;
  keep runtime trace/cost findings separate from operation status.
- Do not promise production latency, reliability or complete model-read coverage
  from a single observed run.
