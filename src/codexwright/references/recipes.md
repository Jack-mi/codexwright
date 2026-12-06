# Capability Recipes

Choose the smallest thing that fully works. The target is a Codex SDK workflow,
not an interchangeable runtime.

| Need | Best fit | Rule | Example |
| --- | --- | --- | --- |
| Deterministic transform | Ordinary code | Tested function, not an Agent | Normalize priority labels |
| External API | Tool | Bounded call, schema, timeout, no raw secrets | `lookup_order` over REST |
| Retrieval / RAG | Tool + ordinary code | Deterministic index, cited search tool | Docs search with source IDs |
| Memory | Ordinary code + state | Persist explicitly; durable memory is a separate feature | Per-session transcript by run ID |
| Approval gate | Host | Host decides; model never self-approves | Approve before sending email |
| Scheduling | Host / ordinary code | Host scheduler or cron, no resident fake loop | Daily digest from CI |
| Per-user credentials | Host | Host holds credentials; pass scoped handles | Codex login plus short-lived token |
| Guardrails | Tool + ordinary code | Deterministic limits at the trust boundary | Reject over-budget requests early |
| Human review | Host approval | Bind the decision to the exact revision | Review a contract before release |
| Evaluation | Generated eval runner | Deterministic assertions; custom metric via extensions | `mas eval` on `tests/eval.json` |
| Trace and cost | Generated observability | On-demand OTLP, `not_a_bill: true` | `mas trace`, `mas cost` |
| Migration | Agent + tools | Capture behavior, rebuild on Codex SDK | Port LangGraph with acceptance cases |
| Adversarial verification | Verification spec + independent review | Declare every applicable adversarial class; the independent verifier probes each one with evidence | Declare `stale_state` because the flow caches artifacts |
| Model selection | Agent spec | Declare only models in the runtime catalog; an unavailable model fails the operation | `model` outside the catalog is rejected |

One Agent is the baseline. Add Agents only with a concrete reason. Skills hold
procedures, tools perform bounded operations, ordinary code handles deterministic
work. HTTP, workers and plugins are optional delivery, not a hosted platform.
Writes, sends and deploys need explicit human approval.

Add a second Agent only when the work units overlap in a way that cannot be
cleanly cut and concurrency actually finishes sooner; decide once and record the
verdict in `baseline.comparison`. Parallel write agents stay rejected: shared
checkouts corrupt each other's diffs and evidence. Verification depth is
independent of model power.
