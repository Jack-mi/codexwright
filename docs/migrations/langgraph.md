# Migrate a LangGraph graph to codexwright

codexwright rebuilds the workflow on the Codex SDK. The Codex SDK is the only
target runtime: the migrated workflow does not keep LangGraph or a graph shim
running beside it.

## When to migrate

Migrate a LangGraph graph when:

- the graph's behavior can be stated as state keys, node order, and transition
  rules;
- you want the Codex SDK to own execution, budgets, state, and verification;
- the value is in the workflow's observable results, not in LangGraph-only
  checkpoint or tracing internals.

Do not migrate yet when the graph depends on runtime behavior you have not
captured, or when its state is too broad to compare with fixed cases.

## What the migration preserves

The migration keeps the external behavior contract:

- the input state shape, for example `{"request": "..."}`;
- the output state keys, for example `request`, `topic`, `stance`, and
  `bullets`;
- node order and the conditional branch that skips summarization for an empty
  request;
- the topic and stance vocabularies;
- the deterministic bullet format and word count.

LangGraph nodes, edges, and dependency are retired only after the new workflow
passes its checks. Captured inputs, outputs, errors, permissions, side effects,
and recovery criteria belong in the migration evidence.

## The migration envelope

Register the selected project, then invoke `migrate`. `invoke` prepares a
proposal; it does not modify the target.

```text
codexwright_preflight({})
codexwright_register({"path": "/absolute/path/to/project"})

codexwright_invoke({"envelope": {
  "workspace_id": "ws_RETURNED_ID",
  "goal": "Migrate the research-note graph to a Codex SDK workflow. Preserve the state keys, topic and stance vocabularies, the empty-request branch, and the deterministic bullet format.",
  "operation": "migrate",
  "idempotency_key": "langgraph-research-migrate-v1",
  "inputs": [
    {"kind": "file", "path": "graph.py", "source": "user"},
    {"kind": "file", "path": "tests/test_graph.py", "source": "user"}
  ]
}})
```

Read every page of the returned proposal with `codexwright_read`, then call
`codexwright_apply` only after the user approves the exact diff.

## Golden case

The example lives at
[`examples/migrations/langgraph`](https://github.com/Jack-mi/codexwright/tree/main/examples/migrations/langgraph)
and contains:

- `old.py`: a LangGraph-shaped state graph with plain classes, with no LangGraph
  dependency;
- `golden.py`: the migrated behavior adapter, with no codexwright import;
- `cases.json`: inputs and expected outputs.

Run it:

```sh
python -m pytest tests/test_migration_examples.py -q -k langgraph
```

The test loads both files by path and asserts that every case matches the
expected output. It is an adapter-agreement check, not a real LangGraph run.

## Limits

- `old.py` simulates the graph. LangGraph was not installed or executed for this
  fixture.
- Passing cases prove that `old.py` and `golden.py` agree on the captured
  contract. They do not prove original-runtime parity.
- Parity with the real graph would require executing it against the same golden
  inputs and comparing outputs, errors, permissions, side effects, and recovery.
  That was not done here.
- This fixture does not prove that a codexwright migration proposal was
  generated, approved, applied, or verified with a live SDK run. Keep the
  migration's `parity_claim` unverified until that execution exists.
