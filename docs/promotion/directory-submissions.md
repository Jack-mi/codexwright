# MCP & Coding-Agent Directory Submissions

Ready-to-paste lines, metadata, and step-by-step instructions for listing `codexwright` (`0.5.0`, Apache-2.0) across MCP registries, curated GitHub lists, and web directories.

## Shared Metadata Reference

- **Project / Title**: `codexwright`
- **Registry Namespace Name**: `io.github.Jack-mi/codexwright`
- **Version**: `0.5.0`
- **License**: `Apache-2.0`
- **Repository**: `https://github.com/Jack-mi/codexwright`
- **Documentation**: `https://jack-mi.github.io/codexwright/`
- **PyPI Package**: `codexwright` (publish via `docs/release.md` before running `mcp-publisher publish`)
- **Transport**: `stdio` (`python -m codexwright.mcp_server`)
- **Supported Hosts**: `Codex`, `Claude Code`, `OpenCode`, and any stdio MCP client
- **One-line summary (<=100 chars)**:
  `Approval-gated Codex SDK workflow builder with lifecycle Skills, staged diff review, and evals.`
- **Standard summary (1-2 sentences, non-promotional)**:
  `Approval-gated Codex SDK workflow architect and local stdio MCP builder with 5 lifecycle Agent Skills across Codex, Claude Code, and OpenCode. Stages exact diff proposals for human approval before writing files and outputs standalone Codex SDK packages with deterministic eval, OTLP trace, cost, Docker, and CI scaffolds.`

## Recommended Submission Order

1. Glama was submitted for review on 2026-12-01; wait for the listing before opening a PR to `punkpeye/awesome-mcp-servers` (which requires a Glama backlink).
2. `mcp.so` showed only a paid `$39` submission action; no payment was made. `pulsemcp.com` says submissions are temporarily paused. `smithery.ai/new` leads to its registry/service migration notice. `appcypher/awesome-mcp-servers` is archived and no longer accepts PRs.
3. Submit to **`punkpeye/awesome-mcp-servers`** once a Glama backlink or badge is present on the project README or docs site.
4. Publish `codexwright==0.5.0` to PyPI (including the PyPI README ownership marker) and run **`mcp-publisher`** for the **Official MCP Registry**.
5. Submit the Web UI Issue Form on **`hesreallyhim/awesome-claude-code`** once the repository satisfies its age/activity or star threshold.

---

## 1. `punkpeye/awesome-mcp-servers`

- **Repository**: [https://github.com/punkpeye/awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers)
- **Target section in `README.md`**: `### 🤖 <a name="coding-agents"></a>Coding Agents` (alphabetical order by `owner/repo`; alternative section: `### 💻 <a name="developer-tools"></a>Developer Tools`)
- **Legend icons used**: `🐍` (Python), `🏠` (Local Service), `🍎` (macOS), `🪟` (Windows), `🐧` (Linux)

### Ready-to-paste PR line

```markdown
- [Jack-mi/codexwright](https://github.com/Jack-mi/codexwright) [![Jack-mi/codexwright MCP server](https://glama.ai/mcp/servers/Jack-mi/codexwright/badges/score.svg)](https://glama.ai/mcp/servers/Jack-mi/codexwright) 🐍 🏠 🍎 🪟 🐧 - Approval-gated Codex SDK workflow builder and local stdio MCP service with 5 lifecycle Agent Skills, paged diff review, and standalone workflow scaffolds (`mas eval`, OTLP `trace`, `cost`) for Codex, Claude Code, and OpenCode.
```

### Ready-to-paste PR title & body

- **PR Title**: `Add Jack-mi/codexwright under Coding Agents`
- **PR Body**:

```markdown
## Summary

Adds [Jack-mi/codexwright](https://github.com/Jack-mi/codexwright) under **Coding Agents** in alphabetical order.

- **What it does**: Local stdio MCP builder service + 5 lifecycle Agent Skills (`codexwright`, `build`, `eval`, `deploy`, `observe`) for designing, migrating, editing, and verifying standalone OpenAI Codex SDK workflows from Codex, Claude Code, or OpenCode. `invoke` stages an exact diff proposal; `apply` requires page-by-page human approval.
- **License**: Apache-2.0
- **Glama listing & backlink**: Listed at `https://glama.ai/mcp/servers/Jack-mi/codexwright` (backlink included in `[README.md / docs site URL]`).
```

### Submission steps

1. Register and claim `Jack-mi/codexwright` on [https://glama.ai/mcp/servers](https://glama.ai/mcp/servers) first (`punkpeye/awesome-mcp-servers` checks for a backlink to your Glama server page from your `README.md` or project website before merging).
2. Add the Glama link or score badge to the project `README.md` or documentation site.
3. Fork `punkpeye/awesome-mcp-servers`, create branch `add-codexwright`, insert the markdown bullet alphabetically under `### 🤖 <a name="coding-agents"></a>Coding Agents` in `README.md`, and open the PR with the backlink noted in the PR description.

---

## 2. `appcypher/awesome-mcp-servers`

- **Status:** Archived upstream. A fork/branch was prepared, but GitHub rejected
  PR creation because the archived repository does not accept pull requests.
  Do not count this as a submission.
- **Repository**: [https://github.com/appcypher/awesome-mcp-servers](https://github.com/appcypher/awesome-mcp-servers)
- **Target section in `README.md`**: `## 💻 <a name="development-tools"></a>Development Tools` (alternative section: `## ⚙️ <a name="workflow-automation"></a>Workflow Automation`)

### Ready-to-paste PR line

```markdown
- [codexwright](https://github.com/Jack-mi/codexwright) - Approval-gated Codex SDK workflow architect and stdio MCP builder with lifecycle Agent Skills, staged diff review, and standalone eval/trace/Docker scaffolds across Codex, Claude Code, and OpenCode.
```

### Ready-to-paste PR title & body

- **PR Title**: `Add codexwright to Development Tools`
- **PR Body**:

```markdown
Adds [codexwright](https://github.com/Jack-mi/codexwright) (Apache-2.0) under **Development Tools**.

`codexwright` is a local stdio MCP server and lifecycle Skill suite that turns goals, repositories, diagrams, or failing traces into standalone Codex SDK packages with staged human-approved diffs and deterministic `mas eval` / OTLP `trace` tooling.
```

### Submission steps

1. Search open/closed PRs in `appcypher/awesome-mcp-servers` to confirm no duplicate exists.
2. Fork `appcypher/awesome-mcp-servers` and create branch `add-codexwright`.
3. Insert the line in `README.md` under `## 💻 <a name="development-tools"></a>Development Tools` (keep alphabetical order and strip trailing whitespace).
4. Open a single-entry Pull Request with the title and body above.

---

## 3. `hesreallyhim/awesome-claude-code`

- **Repository**: [https://github.com/hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code)
- **Submission channel**: **Web UI Issue Form only** — [https://github.com/hesreallyhim/awesome-claude-code/issues/new?template=recommend-resource.yml](https://github.com/hesreallyhim/awesome-claude-code/issues/new?template=recommend-resource.yml)
- **Important repository rules**:
  - **Do NOT open a Pull Request** and **do NOT submit via `gh` CLI** (external PRs are blocked and automated submissions risk repository interaction restrictions; a human must submit via the browser form).
  - Entry gate: the repository must either (a) be at least **14 days old** since the first commit on `main` with subsequent active commits, **or** (b) have at least **100 GitHub stars**.
  - Style rule: factual 1-3 sentence description (10-500 chars), single paragraph, **no emojis**, no second-person sales pitch.

### Ready-to-paste Issue Form fields

- **Issue Title**: `[Resource]: codexwright`
- **Display Name**: `codexwright`
- **Category**: `Agent Orchestration` (alternative: `Skills`)
- **Link**: `https://github.com/Jack-mi/codexwright`
- **Author Name**: `Jack-mi`
- **Author Link**: `https://github.com/Jack-mi`
- **Description** (348 chars, no emojis, factual):

```text
Approval-gated Codex SDK workflow builder with a Claude Code session plugin, five lifecycle Agent Skills, and a shared local stdio MCP server. Stages exact diff proposals from goals, repositories, or failing traces for human review before writing files, and outputs standalone packages with deterministic evals, OTLP traces, and CI scaffolds.
```

### Ready-to-paste README entry line (maintainer list format reference)

```markdown
- [codexwright](https://github.com/Jack-mi/codexwright) by [Jack-mi](https://github.com/Jack-mi) - Approval-gated Codex SDK workflow builder with a Claude Code session plugin, five lifecycle Agent Skills, and a shared local stdio MCP server that stages exact diff proposals for human approval before writing standalone packages.
```

### Submission steps

1. Confirm `Jack-mi/codexwright` meets either the 14-day active history rule or the 100-star threshold, and verify GitHub detects the `Apache-2.0` `LICENSE` file.
2. Open [https://github.com/hesreallyhim/awesome-claude-code/issues/new?template=recommend-resource.yml](https://github.com/hesreallyhim/awesome-claude-code/issues/new?template=recommend-resource.yml) in a browser as a logged-in human user.
3. Paste the fields above, check the first five required confirmation boxes, and **leave the final honeypot checkbox unchecked** (`Do not check the following box - leave it unchecked...`).
4. Submit the issue and verify the automated form-validator bot comments with a passing check.

---

## 4. Official MCP Registry (`mcp-publisher`)

- **Registry API & Portal**: [https://registry.modelcontextprotocol.io](https://registry.modelcontextprotocol.io)
- **Manifest at repo root**: `server.json` (`io.github.Jack-mi/codexwright`, version `0.5.0`, schema `2025-12-11`)

### Prerequisites before publishing

1. **PyPI ownership marker**: The Official MCP Registry verifies PyPI package ownership by checking the PyPI project description (`README.md`) for an exact `mcp-name:` token. Before cutting the PyPI release, include this HTML comment on its own line in `README.md`:

   ```markdown
   <!-- mcp-name: io.github.Jack-mi/codexwright -->
   ```

2. **PyPI release**: Publish `codexwright==0.5.0` to `https://pypi.org/project/codexwright/` following `docs/release.md` (the registry rejects unpublished PyPI versions).
3. **Entrypoint note**: `codexwright` on PyPI provides the setup-only `codexwright` console script while the MCP server runs via `python -m codexwright.mcp_server` (documented at `websiteUrl`).

### Submission steps (`mcp-publisher`)

```sh
# 1. Install mcp-publisher (macOS Homebrew or official GitHub release binary)
brew install mcp-publisher

# 2. Validate server.json locally from the repository root
mcp-publisher validate

# 3. Authenticate with GitHub (must authenticate as Jack-mi to publish under io.github.Jack-mi/*)
mcp-publisher login github

# 4. Publish server.json to https://registry.modelcontextprotocol.io
mcp-publisher publish

# 5. Confirm the published record is live
curl -s "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.Jack-mi/codexwright" | python3 -m json.tool
```

---

## 5. Web MCP Directories

### Common copy-paste config snippet for directory forms

```json
{
  "mcpServers": {
    "codexwright": {
      "command": "python3",
      "args": ["-m", "codexwright.mcp_server"],
      "env": {
        "CODEXWRIGHT_ALLOW_APPLY": "1"
      }
    }
  }
}
```

### 5.1 Glama (`glama.ai/mcp/servers`)

- **URL**: [https://glama.ai/mcp/servers](https://glama.ai/mcp/servers)
- **Submitted:** 2026-12-01 via the logged-in browser session. The site displayed
  `Your server has been submitted for review`. Approval and indexing are still
  pending; do not add a badge or backlink until the listing exists.
- **Repo ownership file**: Root `glama.json` (`{"$schema": "https://glama.ai/mcp/schemas/server.json", "maintainers": ["Jack-mi"]}`)
- **Steps**:
  1. Ensure `glama.json` and `server.json` are pushed to `main` on `https://github.com/Jack-mi/codexwright`.
  2. Visit [https://glama.ai/mcp/servers](https://glama.ai/mcp/servers), click **Add Server**, and submit `https://github.com/Jack-mi/codexwright`.
  3. Sign in with GitHub account `Jack-mi`, open `https://glama.ai/mcp/servers/Jack-mi/codexwright`, and click **Claim Server** (verified automatically via `glama.json`).
  4. Copy the Glama badge markdown if adding a backlink for `punkpeye/awesome-mcp-servers`:
     `[![codexwright MCP server](https://glama.ai/mcp/servers/Jack-mi/codexwright/badges/score.svg)](https://glama.ai/mcp/servers/Jack-mi/codexwright)`

### 5.2 MCP.so (`mcp.so`)

- **Web submit URL**: [https://mcp.so/submit](https://mcp.so/submit)
- **Observed 2026-12-01:** the only visible publishing action was a paid `$39`
  submission. No payment or submission was made.
- **GitHub issue fallback**: [https://github.com/chatmcp/mcpso/issues/new](https://github.com/chatmcp/mcpso/issues/new)
- **Steps**:
  1. Open [https://mcp.so/submit](https://mcp.so/submit) and fill in:
     - **Type**: `MCP Server`
     - **Name**: `codexwright`
     - **URL**: `https://github.com/Jack-mi/codexwright`
     - **Description**: Use the standard 2-sentence summary at the top of this file.
  2. Or open an issue on `chatmcp/mcpso` with title `Submit MCP Server: codexwright` and body:

     ```markdown
     - **Name**: codexwright
     - **Repository**: https://github.com/Jack-mi/codexwright
     - **Documentation**: https://jack-mi.github.io/codexwright/
     - **Category**: Coding Agents / Developer Tools
     - **Transport**: stdio (`python -m codexwright.mcp_server`)
     - **License**: Apache-2.0
     - **Description**: Approval-gated Codex SDK workflow builder and local stdio MCP service with 5 lifecycle Agent Skills, exact diff human approval, and standalone Codex SDK workflow output (`mas eval`, OTLP `trace`, `cost`, Docker, CI).
     ```

### 5.3 PulseMCP (`pulsemcp.com`)

- **Submit URL**: [https://www.pulsemcp.com/submit](https://www.pulsemcp.com/submit)
- **Observed 2026-12-01:** the page says submissions and listing changes are
  temporarily paused. It recommends the Official MCP Registry instead.
- **Steps**:
  1. Open [https://www.pulsemcp.com/submit](https://www.pulsemcp.com/submit) in a browser.
  2. Paste repository URL `https://github.com/Jack-mi/codexwright`, website `https://jack-mi.github.io/codexwright/`, and the standard 2-sentence summary.
  3. Once `io.github.Jack-mi/codexwright` is published to the Official MCP Registry, PulseMCP also ingests and cross-links the official registry metadata automatically.

### 5.4 Smithery (`smithery.ai`)

- **Portal URL**: [https://smithery.ai](https://smithery.ai)
- **Observed 2026-12-01:** `/new` leads to a service migration notice; the old
  accounts, CLI, and proxy submission flow is being retired. No submission was
  made.
- **Steps**:
  1. Sign in at [https://smithery.ai](https://smithery.ai) with GitHub account `Jack-mi`.
  2. Click **Publish Server** (or run `npx -y @smithery/cli mcp publish` after authenticating with `npx -y @smithery/cli login`) and connect `Jack-mi/codexwright`.
  3. Select **Local / stdio** server listing (note: `codexwright` runs locally over stdio against local workspaces and does not expose a hosted multi-tenant HTTP endpoint).
  4. Verify the displayed metadata (`codexwright` `0.5.0`, `Apache-2.0`, stdio config `python3 -m codexwright.mcp_server`, optional `CODEXWRIGHT_ALLOW_APPLY=1`).
