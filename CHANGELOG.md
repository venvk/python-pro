# Changelog

## 0.0.6

- Updates `mcp` to 1.30.0, Black to 26.10.1 and Pylint to 4.0.9, which fix known vulnerabilities in earlier versions.
- The README has a ready-to-paste install command for each MCP client.

## 0.0.5

The number skips to 0.0.5 because the MCP Registry already lists 0.0.4.

### Python Pro works after installation

- The plugin installs its own tools on the first start, with uv or Python 3.11+. In 0.0.1 the MCP server and the language server never started from an installed plugin.
- Hooks no longer fail when the system `python3` is older than 3.11. They stay silent until the tools are ready.
- Agents can call the plugin's MCP tools. Their tool names were wrong, and two of them did not exist.
- A package named `cli` in your project no longer replaces the plugin's own.
- Projects located under a folder named `build`, `dist` or `env` are checked.

### A stricter standard

- New rules: `type_nesting` (at most 3 levels), `bare_generic`, `blocking_call`, `many_parameters` and `large_class`.
- `annotation` covers parameters and empty local values. `slots` covers dataclasses. Both, and `import`, are now errors.
- New rule sheets for SOLID design and for sockets and streams. Rewritten sheets for concurrency (asyncio, threads and processes), HTTP, asyncio and dependencies.
- Library advice covers every field: the user's or project's choice wins, otherwise the lowest level that fits. Packages that the project declares are not questioned.
- The security scan follows import aliases and no longer reports `re.compile`.

### Fixes

- Reports give line numbers for every finding, and leave out noise such as import weights.
- The edit hook keeps an import that is not used yet. `fix` still removes it.
- The dependency graph follows relative imports, `from package import module` and `src` layouts, and refreshes itself.
- `dead_code`, `security_scan_bandit`, `generate_docstrings`, `format_black` and `outline` return correct results. Dead code is judged against the whole project.
- `run_tests` uses the project's own virtual environment.
- isort and Flake8 no longer contradict Black. Linters have 60 seconds instead of 10.
- Recurring mistakes are now recorded, in `~/.cache/python-pro`.
- Generated routers, SQLAlchemy models, tests and command-line programs are valid and follow the standard.
- The prompt hook no longer reacts to other languages. The session hook stays silent in projects without Python.

### Python Pro Review

- New icon, description and documentation.
- Reviews cover threads, processes and design.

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
