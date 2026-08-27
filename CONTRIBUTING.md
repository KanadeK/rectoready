# Contributing to RectoReady

RectoReady welcomes focused bug fixes, documentation improvements, and tests.
Please open an issue before proposing a new capture model or public format; the
v0.1 line intentionally supports only left-to-right bound volumes.

## Development setup

Install [uv](https://docs.astral.sh/uv/), clone the repository, then run:

```console
uv sync --extra dev --locked
uv run --no-sync python scripts/check.py
```

The second command is the complete local acceptance gate and must pass before a
pull request is ready. Do not skip tests, lower assertions, or commit generated
`build/`, `dist/`, `output/`, coverage, or virtual-environment files.

## Change discipline

- Keep changes scoped to one observable problem.
- Add or update a failing test before changing behavior.
- Preserve documented exit codes and `RR101`–`RR107` meanings.
- Treat manifests, CSV files, filesystem paths, and output destinations as
  untrusted boundaries; internal immutable models do not need repeated checks.
- Never mutate source captures. A proposed rename remains an output artifact.
- Update `docs/spec.md` before changing a public input or output contract.
- Add a changelog entry for user-visible behavior.

Use the existing Ruff formatting, strict mypy configuration, and pytest suite.
Commit messages should use an imperative conventional prefix such as `fix:`,
`feat:`, `docs:`, or `test:`.
