# Changelog

## 0.0.1

First release, covering Python Pro and Python Pro Review.

### Python Pro

- Eight-linter pipeline with a deterministic fix flow shared by the CLI, MCP server and edit hooks.
- 50 MCP tools for validation, linting, annotation checks, skill detection and runtime profiling. Batch requests accept up to 500 paths and the fix pipeline handles eight files at a time.
- Lint-on-edit hooks, the Python Pro skill and editor integration through LSP.
- Ruff unsafe fixes and automatic `__slots__` insertion stay off by default. Set `PYTHON_PRO_UNSAFE_FIXES=1` and `PYTHON_PRO_ADD_SLOTS=1` to opt in.

### Python Pro Review

- Read-only `/review` command and six agents: python-reviewer, async-auditor, type-hardener, api-builder, refactor-modernizer, test-author.
- Findings come ordered by impact, each with a location, a triggering input, the smallest fix and a regression test.
