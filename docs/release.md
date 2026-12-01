# Release Checklist

The repository is PyPI-ready but publication is a human release action. No API
token is stored in the repository.

## One-time PyPI setup

1. Create the `codexwright` project on PyPI if it does not exist.
2. Add a trusted publisher for this repository:
   - owner/repository: `Jack-mi/codexwright`
   - workflow: `release.yml`
   - environment: `pypi`
3. Keep the GitHub environment `pypi` protected if the account uses required
   reviewers.

PyPI expects the owner/repository `Jack-mi/codexwright`, workflow name
`release.yml`, and environment `pypi`. The first `v0.5.0` tag attempt returned
`invalid-publisher` because these settings had not been configured; the package
build itself succeeded. Configure the publisher, then rerun the `publish` job
or publish the next tagged release.

## Before tagging

```sh
python -m pytest -q
uv build --wheel --out-dir dist
uv venv --python 3.13 /tmp/release-venv
uv pip install --python /tmp/release-venv/bin/python dist/*.whl
/tmp/release-venv/bin/python scripts/installed_wheel_check.py
```

Confirm `pyproject.toml` and `plugin.json` carry the same version, the wheel
contains `codexwright/skill/*/SKILL.md` (all five Skills), their `references/`
files and `LICENSE`, and the changelog/README does not claim unverified
behavior.

## Publish

The tag also starts the PyPI publish job. Until the `pypi` environment and
trusted publisher are configured, that job is expected to stop with an
authentication/configuration error; this is not a published release. Do not tag
to create only a GitHub Release if an expected-red PyPI job is not acceptable.

```sh
git tag v0.5.0
git push origin v0.5.0
```

The tag triggers `.github/workflows/release.yml`, which builds the wheel and
publishes it through PyPI trusted publishing. Do not push a tag from an
unreviewed working tree.

## After publishing

```sh
uvx --from codexwright codexwright setup
uvx --from codexwright codexwright info
```

Verify the installed Skill and MCP server in a fresh host session. If the
release is wrong, yank it on PyPI and publish a fixed patch version; do not
reuse the tag.

## Limits

- A successful workflow run is not a PyPI publication.
- The release workflow has no API token fallback and no retry loop.
- Marketplace publication is separate and is not performed by this workflow.
