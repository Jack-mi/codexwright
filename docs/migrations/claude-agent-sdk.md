# Migrate a Claude Agent SDK workflow to codexwright

codexwright rebuilds the workflow on the Codex SDK. The Codex SDK is the only
target runtime: the migrated workflow does not keep the Claude Agent SDK query
loop or a second agent runtime running beside it.

## When to migrate

Migrate a Claude Agent SDK workflow when:

- the observable behavior can be captured from the prompt, the message stream,
  and the final result;
- you want the Codex SDK to own execution, budgets, state, and verification;
- the value is in the workflow's output contract, not in SDK-only options or
  host integrations.

Do not migrate yet when the workflow depends on tool permissions, hooks, or
session behavior you have not captured, or when you cannot run representative
prompts to compare results.

## What the migration preserves

The migration keeps the external behavior contract:

- the prompt shape, for example `{"incident": "..."}`;
- the final output shape, for example `severity`, `summary`, and `next_action`;
- the severity vocabulary and the rule that picks it;
- the first-sentence summary rule and the empty-input default;
- the next-action mapping for each severity.

The Claude Agent SDK query loop, options, and dependency are retired only after
the new workflow passes its checks. Captured inputs, outputs, errors,
permissions, side effects, and recovery criteria belong in the migration
evidence.

## The migration envelope

Register the selected project, then invoke `migrate`. `invoke` prepares a
proposal; it does not modify the target.

```text
codexwright_preflight({})
codexwright_register({"path": "/absolute/path/to/project"})

codexwright_invoke({"envelope": {
  "workspace_id": "ws_RETURNED_ID",
  "goal": "Migrate the incident summarizer to a Codex SDK workflow. Preserve the severity vocabulary, first-sentence summary rule, next-action mapping, and empty-input default.",
  "operation": "migrate",
  "idempotency_key": "claude-incident-migrate-v1",
  "inputs": [
    {"kind": "file", "path": "agent.py", "source": "user"},
    {"kind": "file", "path": "tests/test_agent.py", "source": "user"}
  ]
}})
```

Read every page of the returned proposal with `codexwright_read`, then call
`codexwright_apply` only after the user approves the exact diff.

## Golden case

The example lives at
[`examples/migrations/claude-agent-sdk`](https://github.com/Jack-mi/codexwright/tree/main/examples/migrations/claude-agent-sdk)
and contains:

- `old.py`: a Claude Agent SDK-shaped `query()` message stream and
  `ResultMessage.result` handler, simulated with the standard library only;
- `golden.py`: the migrated behavior adapter, with no codexwright import;
- `cases.json`: inputs and expected outputs.

Run it:

```sh
python -m pytest tests/test_migration_examples.py -q -k claude_agent_sdk
```

The test loads both files by path and asserts that every case matches the
expected output. It is an adapter-agreement check, not a real Claude Agent SDK
run.

## Limits

- `old.py` simulates the SDK. The Claude Agent SDK was not installed or executed
  for this fixture.
- Passing cases prove that `old.py` and `golden.py` agree on the captured
  contract. They do not prove original-runtime parity.
- Parity with the real workflow would require executing it against the same
  golden inputs and comparing outputs, errors, permissions, side effects, and
  recovery. That was not done here.
- This fixture does not prove that a codexwright migration proposal was
  generated, approved, applied, or verified with a live SDK run. Keep the
  migration's `parity_claim` unverified until that execution exists.
