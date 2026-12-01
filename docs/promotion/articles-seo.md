# Long-tail technical articles

Drafts only. Nothing here has been posted. Links refer to the public repository and documentation site.

## Article 1 - English

Title: Stop Defaulting to 3 Agents: Rebuilding CrewAI and LangGraph Pipelines on the Codex SDK

Target searches: migrate CrewAI to OpenAI Codex SDK, LangGraph to Codex SDK, single agent vs multi-agent architecture, Codex SDK workflow tutorial.

Most Agent workflow demos start with a `Researcher`, a `Writer`, and a `Reviewer`. That diagram is easy to explain. The failure modes are less photogenic.

A small support-triage workflow does not need three model identities. It needs a deterministic behavior contract: given a ticket, return a priority and a reason. Splitting that into three Agents adds handoffs, turns, and opportunities for an intermediate result to disappear. It also makes it harder to tell whether a change actually preserved behavior.

We built [codexwright](https://github.com/Jack-mi/codexwright) because we kept running into the opposite question in production: not "how many Agents should this use", but "which parts need a model at all?"

### Start With the Behavior Contract, Not the Agent Count

Consider a CrewAI-shaped triage step. Its inputs and outputs are more important than its class names:

```python
def handle(payload):
    return _crew.kickoff({"ticket": payload["ticket"]})
```

The output is ordinary JSON. For an outage ticket, it returns an urgent priority and the keyword that matched. A billing question returns a high priority; a documentation question returns low; an empty ticket defaults to normal.

That behavior should survive a migration. Changing a framework is not permission to quietly change ticket priorities.

The same rule applies to LangGraph. The graph edges describe the current runtime's control flow, not necessarily what the user wants. Before moving a graph to another SDK, write down which transitions and state fields are part of the external contract. A graph that serializes work into one deterministic classifier may become a single function. A graph that actually needs independent context can keep more than one Agent.

### A Four-Way Selection Rule

This is the rule we use before generating any workflow code:

| Need | Choose |
| --- | --- |
| Deterministic parsing, normalization, or validation | Ordinary code |
| Bounded network access or a defined external operation | A tool with schema, timeout, and error mapping |
| A reusable operating procedure for a coding agent | A Skill |
| Open-ended judgment or orchestration | An Agent |

The table looks obvious when written down. In practice, "ordinary code" is often the answer hidden behind an `Agent` class.

The triage keyword classifier is a good example. After migration, the behavior-preserving core is a Python function. A Codex SDK Agent can decide when to call it, but it should not reinvent the classification rules on each run. If the priority mapping changes, edit the function and rerun the dataset. The resulting evidence is much easier to review than a rewritten system prompt.

### Migration Without Losing the Original Acceptance Cases

Our repository includes executable migration fixtures for CrewAI, LangGraph, and Claude Agent SDK. The pattern is deliberately unglamorous:

1. Record representative old inputs and expected outputs.
2. Keep those cases as the acceptance contract.
3. Rebuild the workflow on the Codex SDK.
4. Run the same cases against the new output.
5. Keep failed or unmeasured behavior visible.

For the CrewAI example, the old path uses `Crew.kickoff()`. The migrated path exposes a small `triage()` function and an adapter with the same `handle(payload)` contract. Both paths are tested against the same `cases.json`. A golden migration is not a claim that every CrewAI feature has a Codex SDK equivalent. It is proof that the specific behavior you selected was preserved.

The detailed guides are in the [CrewAI migration guide](https://jack-mi.github.io/codexwright/migrations/crewai.html) and [LangGraph migration guide](https://jack-mi.github.io/codexwright/migrations/langgraph.html).

### Where the Builder Fits

You can ask your coding agent to migrate the code directly. Sometimes that is enough for a one-off change. It gets harder when the workflow keeps evolving: you need to know which proposal was reviewed, whether the target changed since review, and which checks actually ran.

codexwright supplies that engineering layer. It runs as a local MCP service with lifecycle Skills inside Codex, Claude Code, or OpenCode. The builder separates construction from application:

```text
invoke -> exact proposal -> page-by-page human review -> apply -> verify
```

`invoke` stages files and never writes the target. `apply` is exposed only when configured, and it requires approval bound to the proposal, specification revision, and workspace snapshot. A model saying "done" does not make a failed check pass.

The generated project is standalone. It does not import codexwright at runtime. It has a library, a `mas` CLI, and task-level MCP entrypoints. You can run its deterministic checks locally, export OTLP traces, and evaluate a dataset:

```sh
mas eval --dataset tests/eval.json --min-pass-rate 1.0
mas analyze --report artifacts/eval.json
```

`mas analyze` groups failed and errored cases by normalized error text. It does not pretend to be a semantic LLM judge. If you need a model judge, declare a project-local custom metric in `workflow.extensions.json`.

### The Analogy That Clarifies the Scope

What Google's `agents-cli` is to ADK, codexwright aims to be to the OpenAI Codex SDK: an engineering layer around the SDK, not another universal Agent runtime. The difference is that codexwright couples its Skills with a stateful, approval-gated MCP builder and a single-Agent-first selection rule.

If your task needs a model, use the Codex SDK. If your pipeline is deterministic, keep the function. If you already have a CrewAI or LangGraph system, start by preserving its behavior instead of redrawing its architecture.

Source, installation, and the acceptance ledger are at [github.com/Jack-mi/codexwright](https://github.com/Jack-mi/codexwright). The project is Apache-2.0. Check the current implementation status before treating local acceptance as production proof.

---

## Article 2 - 中文

标题：别再上来就搭三个 Agent 了：我们如何给 Codex SDK 补上类似 Google agents-cli 的工程层

目标检索：Codex SDK 实战、Codex SDK 教程、Claude Code MCP 工作流、多 Agent 架构选型、Google agents-cli 对比。

很多 Agent 工作流的教程，开头都是一张熟悉的图：Researcher 负责查资料，Writer 负责写内容，Reviewer 负责验收。三个角色排开，看上去就像一支完整团队。

真正让它跑起来以后，问题往往跟图没什么关系。中间结果在交接时丢了，验收角色替上游错误背书，为了改一个提示词把整套编排重跑一遍。最后你发现，业务要的只是一个稳定的输入输出，代码里却养了三套上下文。

我们做 codexwright，不是想再给 Codex SDK 套一个多 Agent 模板，而是想先把工程问题说清楚：哪一步需要模型判断，哪一步只是普通代码，哪一次文件修改经过真人确认，哪次行为变化有测试证据。

### 先看任务，不要先看 Agent 数量

拿工单分类举例。用户给一段工单文本，系统返回优先级和原因。这个任务的规则并不神秘：遇到 outage、breach、down 就归 urgent；遇到 billing、refund 就归 high；遇到 how do i、docs 就归 low。空白文本回退到 normal。

如果原来在 CrewAI 里，这通常会被包成 Agent、Task 和 Crew。看业务接口，真正需要保住的是 `handle(payload)` 接收工单，返回同样结构的 JSON。

迁移到 Codex SDK 的时候，第一步不是把类名逐个翻译一遍，而是把原来的输入输出样例留下来。普通分类规则写成一个函数，Codex SDK 的 Agent 负责决定什么时候调用它。这样规则修改落在函数里，测试能直接比对新旧结果，不用每次靠一段长提示词碰运气。

LangGraph 也类似。图上的节点和边是旧运行时的控制流，不等于业务上必须的架构。先把哪些状态字段、哪些转移关系属于外部契约列清楚，再决定保留多少个 Agent。原来串行做确定性分类的图，迁移后完全可以缩成一个函数；真正需要独立上下文的任务，才值得拆成多个 Agent。

仓库里的 `examples/migrations/crewai`、`examples/migrations/langgraph` 和 `examples/migrations/claude-agent-sdk` 就是按这个思路做的可执行 golden case。每个框架都有 `old.py`、`golden.py` 和一组共享输入输出，测试先验证旧逻辑，再验证迁移后的逻辑，最后要求两者一致。它证明的是选中的行为保住了，不是宣称所有框架能力都能无损互换。

### 四种选择，覆盖绝大多数需求

| 实际需求 | 该选什么 |
| --- | --- |
| 解析、格式化、校验等确定性逻辑 | 普通代码 |
| 调用外部 API、查数据等边界明确的动作 | 带 schema、超时和错误处理的 Tool |
| 编码代理需要重复执行的一套操作流程 | Skill |
| 开放性判断、需要编排的工作 | Agent |

这张表写在 `docs/capability-recipes.md` 里。它听起来朴素，实际使用时最重要的一条是：不要因为一段逻辑出现在 Agent 项目里，就默认它应该交给模型。

模型适合处理不确定的部分。确定性的规则留在普通代码里，迁移和回归都便宜得多。工具则要把网络、超时、输入输出约束写清楚，不能给一个笼统的 shell 让模型自由发挥。

### 提示词之外，还需要工程层

只让编码代理照着需求直接写，一次性小改动当然可以。连续改几轮以后，麻烦就出现了：现在审查的是哪一版提案，审查之后工作区有没有被改过，模型说的验证到底跑了什么，失败之后是不是又把未知写入重放了一遍。

codexwright 把这些事情放进一个本地 MCP 服务里。Skill 负责告诉 Codex、Claude Code 或 OpenCode 怎么用，服务负责保存工作区、版本化架构和提案，并执行确定性检查。流程不是一句"已修复"，而是：

```text
invoke -> 精确提案 -> 逐页人工审查 -> apply -> verify
```

`invoke` 只准备提案，不写目标目录。`apply` 只有在显式配置后才暴露，而且审批绑定提案内容、架构版本和工作区快照。旧审批、改过的提案、已经用掉的审批都不能再拿来写文件。目标有外部修改时，应用会停下，不会把用户的文件直接覆盖掉。

生成出来的项目本身不依赖 codexwright。它是独立的 Codex SDK Python 包，有库接口、`mas` CLI 和任务级 MCP。项目可以单独安装、单独运行、单独验收，不需要把构建器带进生产运行时。

### 评测和观测也留在生成项目里

有了 `tests/eval.json`，就可以跑：

```sh
mas eval --dataset tests/eval.json --min-pass-rate 1.0
mas analyze --report artifacts/eval.json
```

`eval` 跑确定性断言，把结果绑定到数据集和架构版本。`analyze` 按规范化错误文本把失败和异常聚类，先帮你看到重复故障，不假装自己已经具备语义判断。需要模型裁判时，通过 `workflow.extensions.json` 声明项目内的自定义 metric。

还有 `mas compare` 比较新旧报告，`mas trace` 输出可选的 OTLP 证据，`mas cost` 报告 token、轮次和耗时。费用输出明确标记不是账单，单次运行也不会被包装成生产性能结论。

### 和 Google agents-cli 的关系

生态位上，可以这么理解：Google 的 agents-cli 之于 ADK，相当于 codexwright 之于 OpenAI Codex SDK。两者都围绕 SDK 提供工程层，而不是另造一个通用运行时。

实现侧重点不同。codexwright 把五段式 Skill 和一个有状态的审批型 MCP 构建服务放在一起，默认单 Agent 起步，要求新增 Agent 有理由和基线对照。Codex、Claude Code、OpenCode 都能作为宿主入口，但生成项目仍然跑在 Codex SDK 上，不因为换了宿主编码代理就换了一套运行时抽象。

项目地址：[github.com/Jack-mi/codexwright](https://github.com/Jack-mi/codexwright)。文档和迁移指南在 [jack-mi.github.io/codexwright](https://jack-mi.github.io/codexwright/)，源码采用 Apache-2.0。当前实现状态、未完成的宿主 UI 验收和 live 编辑回归都写在仓库台账里，不把本地通过说成生产已验证。

