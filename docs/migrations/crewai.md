# Migrate a CrewAI crew to codexwright

codexwright rebuilds the workflow on the Codex SDK. The Codex SDK is the only
target runtime: the migrated workflow does not keep CrewAI, a Crew/Task shim, or
a second agent runtime running beside it.

## When to migrate

Migrate a CrewAI crew when:

- the crew is small enough to describe as a few inputs, outputs, and rules;
- you want the workflow to run on the Codex SDK with typed work packets,
  host-owned controls, and verifiable checks;
- the crew's value is in its behavior contract, not in CrewAI-only internals
  such as delegation or memory tuning.

Do not migrate yet when the crew depends on behavior you have not captured, or
when you cannot run enough representative inputs to compare results.

## What the migration preserves

The migration keeps the external behavior contract:

- the request shape, for example `{"ticket": "..."}`;
- the output shape, for example `{"priority": ..., "reason": ...}`;
- the priority vocabulary and the order in which keyword groups are checked;
- the default for an empty request;
- the requirement that the reason names the matched rule.

CrewAI classes, `kickoff`, and the CrewAI dependency are retired only after the
new workflow passes its checks. Captured inputs, outputs, errors, permissions,
side effects, and recovery criteria belong in the migration evidence.

## The migration envelope

Register the selected project, then invoke `migrate`. `invoke` prepares a
proposal; it does not modify the target.

```text
codexwright_preflight({})
codexwright_register({"path": "/absolute/path/to/project"})

codexwright_invoke({"envelope": {
  "workspace_id": "ws_RETURNED_ID",
  "goal": "Migrate the ticket-triage crew to a Codex SDK workflow. Preserve the {priority, reason} output shape, the priority vocabulary, keyword precedence, and the empty-ticket default.",
  "operation": "migrate",
  "idempotency_key": "crewai-triage-migrate-v1",
  "inputs": [
    {"kind": "file", "path": "crew.py", "source": "user"},
    {"kind": "file", "path": "tests/test_crew.py", "source": "user"}
  ]
}})
```

Read every page of the returned proposal with `codexwright_read`, then call
`codexwright_apply` only after the user approves the exact diff.

## Golden case

The example lives at
[`examples/migrations/crewai`](https://github.com/Jack-mi/codexwright/tree/main/examples/migrations/crewai)
and contains:

- `old.py`: a CrewAI-shaped crew using plain classes, with no CrewAI dependency;
- `golden.py`: the migrated behavior adapter, with no codexwright import;
- `cases.json`: inputs and expected outputs.

Run it:

```sh
python -m pytest tests/test_migration_examples.py -q -k crewai
```

The test loads both files by path and asserts that every case matches the
expected output. It is an adapter-agreement check, not a real CrewAI run.

## Limits

- `old.py` simulates the crew. CrewAI was not installed or executed for this
  fixture.
- Passing cases prove that `old.py` and `golden.py` agree on the captured
  contract. They do not prove original-runtime parity.
- Parity with the real crew would require executing it against the same golden
  inputs and comparing outputs, errors, permissions, side effects, and recovery.
  That was not done here.
- This fixture does not prove that a codexwright migration proposal was
  generated, approved, applied, or verified with a live SDK run. Keep the
  migration's `parity_claim` unverified until that execution exists.
