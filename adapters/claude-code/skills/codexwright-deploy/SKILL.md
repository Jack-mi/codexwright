---
name: codexwright-deploy
description: Prepare delivery for a generated Codex SDK workflow with codexwright. Covers the generated Dockerfile, CI, health check and optional HTTP, worker or plugin delivery.
version: "0.5.0"
metadata:
  requires:
    bins: [codexwright]
    codexwright: ">=0.5.0"
    mcp_tools: [codexwright_invoke, codexwright_read, codexwright_status, codexwright_apply]
---

# Codexwright Deploy

Use this phase when the user wants to run or deliver a generated workflow.
Deployment helpers are generated files, not a hosted product.

## Generated delivery files

- `Dockerfile`: `python:3.13-slim`, installs the package, sets
  `WORKFLOW_STATE_DIR=/state`, declares a volume, runs `healthcheck.py` as the
  health check and enters through `mas`.
- `.dockerignore`
- `.github/workflows/ci.yml`: installs the package, runs `pytest` when `tests/`
  exists, runs `mas eval --dataset tests/eval.json --min-pass-rate 1.0` when the
  dataset exists, then runs `python healthcheck.py`.
- `healthcheck.py`: confirms `architecture.json` targets the Codex SDK and the
  generated package imports.

Run locally as:

```sh
docker build -t <name> .
docker run --rm -v "$PWD/state:/state" <name> --help
```

## Optional delivery

HTTP endpoints, resident workers and target plugins can be requested as
delivery requirements. They are optional, not default scaffold output, and not a
prebuilt hosting product. Internal Agents do not each need a public endpoint;
the generated workflow exposes one task-level service.

## Boundaries

- No hosted deployment, control plane or always-on platform is supplied.
- Do not push images, publish packages or deploy from analysis as a side effect.
- State lives in the configured state directory; secrets stay with Codex, never
  in the generated files or this conversation.
- If delivery changes generated code, use the normal proposal, review and apply
  path. Do not edit around `codexwright_apply`.
