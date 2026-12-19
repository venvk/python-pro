---
name: python-pro
description: Use when writing, reviewing or fixing Python 3.11+ code, editing requirements.txt, ruff.toml, mypy.ini or pytest.ini, or interpreting python-pro hook and linter diagnostics.
---

# Python Pro

Preserve behavior and correctness first. Use the smallest change that meets the
project's Python standard. Read the relevant tests and configuration before editing.
Keep changes out of virtual environments, installed packages, generated build output,
dependency directories, caches and Git metadata.

## File and type conventions

- Start each `.py` file with a shebang, a path comment, then the future import below.
  Keep lines within 88 characters. Use `snake_case` for functions and variables,
  `PascalCase` for classes and uppercase acronyms such as `HTTPClient`.
- Import exact names at module scope. Group standard library, third-party and local
  imports. Use relative imports and explicit `__all__` for package re-exports.
- Annotate parameters, returns, variables and attributes. Use concrete types,
  `Protocol`, `TypedDict` or generics. Use `T | None` for nullable values. Avoid
  `Any` and `Optional` entirely. Reserve `object` for opaque input and narrow it before use.
- Parametrize every generic: `list[str]`, never a bare `list`. Write a generic function or
  class when one shape serves several types. Nest types at most 3 levels deep, then name
  the inner part with a type alias, dataclass or `TypedDict`.
- Use `__slots__` on every class, `__slots__ = ()` for stateless namespaces and
  `@dataclass(slots=True)` for records. Enums, exceptions, protocols, Pydantic and ORM
  models are exempt. Use `ClassVar` for class constants and
  uppercase names for module constants. Use `Decimal` for money.
- Give public classes and functions an imperative docstring. Start with a one-line
  summary and add details for complex contracts. Keep private helpers and dunder
  methods free of boilerplate. Comments explain why a choice matters.

```python
#!/usr/bin/env python3
# catalog/prices.py — Look up an optional unit price.
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import ClassVar


@dataclass(slots=True)
class Price:
    """Store a unit price in the catalog currency."""

    CURRENCY: ClassVar[str] = "EUR"
    amount: Decimal | None = None

    def display(self) -> str:
        """Format a known price, including zero."""
        if self.amount is None:
            return "Unavailable"
        return f"{self.amount:.2f} {self.CURRENCY}"
```

## Design

- Give each function and class one responsibility. Separate input and output from rules.
- Depend on small `Protocol` types passed as parameters. Do not construct clients, clocks
  or repositories inside business logic. Keep side effects at the edges.
- Prefer composition to inheritance. A subclass must work wherever its base does.
- Extend by adding code, such as a registry entry or a new implementation.
- Remove duplicated knowledge, keep things simple, and build only what was asked for. One
  implementation with one caller needs no interface. See `skills/design.md`.

## Control flow and failures

- Prefer guard clauses. Use `match/case` for value dispatch with three or more
  branches. Extract nested dispatch. Use `is None` and `is not None` when zero,
  `False` or an empty collection is valid. Test booleans directly.
- Initialize mutable defaults inside the function when the argument is `None`.
  Validate required input explicitly. Reserve `assert` for tests.
- Catch specific exceptions. Preserve causes with `raise ... from exc`. A broad
  handler may log and re-raise. Use a module logger and lazy formatting.
- Keep functions focused. Separate orchestration from independent tasks, extract
  repeated logic and remove unused variables. Inline single-use values when clear.
  Use named sort keys and `@wraps` on decorators. Prefer module functions for
  stateless work. The validator flags duplicate bodies and functions over 60
  statements. The pipeline reports cyclomatic complexity above 10.

## Resources and dependencies

- Use the library that the user names or the project already uses. Preserve its pinned
  version. You may mention a better option once.
- With no choice made, propose the lowest level that fits, in every field: the standard
  library (`socket`, `asyncio` streams, `sqlite3`), then a thin fast package (`httpx`,
  `asyncpg`, `msgspec`), then a toolkit, then a framework or ORM when its features are
  needed. Say what the choice buys. Never hand-write cryptography, TLS or HTTP parsing.
  See `skills/dependencies.md`.
- Specify arguments explicitly, especially for models, APIs and configuration.
  Use named arguments where ordering is ambiguous. Use `lru_cache` with a finite
  size for pure synchronous functions. Use SHA-256 or stronger for security hashes.
- Match concurrency to the work: `asyncio` for many waits, threads for blocking libraries,
  `ProcessPoolExecutor` for CPU-bound Python, an event loop with a process pool for both.
  Stay sequential when there is nothing to gain. Never block the event loop. Protect
  state shared between threads with a lock. See `skills/concurrency.md`.
- Bound concurrency, apply timeouts, reuse
  clients and pools, and clean up resources on cancellation. Stream large inputs.
  Use sets for membership and immutable collections for fixed data. Bound caches
  and cache only reusable results. A coroutine object cannot be awaited twice.
- Use `pathlib` and resolve bundled resources relative to `__file__`. Pass process
  arguments explicitly. Avoid `shell=True`, `eval`, `exec` and untrusted pickle or
  marshal data. Parameterize SQL. Use `secrets` for tokens, verified TLS, secure
  temporary files and established cryptography. Keep credentials out of source.
- Consult the matching sheets in `skills/` for domain guidance. Start with
  `typing.md` for types, `design.md` for structure, `async.md` and `concurrency.md` for
  parallel work, `network.md` and `http.md` for clients, `database.md` for queries and
  `testing.md` for tests. `skills/detector.py`
  maps source patterns to these sheets.

## Edit hooks and verification

The edit hooks read `tool_input.file_path` from the event. Post-edit operates on
an existing `.py` file. It applies codemods, Ruff fixes, Black and a second codemod
pass in place. It then reports remaining Ruff and internal diagnostics with their line
numbers. It keeps unused imports and reports them as `F401`. Review the diff. The edited script itself runs only with `PYTHON_PRO_RUN_ON_EDIT=1`.

| Goal | Action |
| --- | --- |
| Enable Ruff's unsafe fixes | Set `PYTHON_PRO_UNSAFE_FIXES=1`. |
| Enable automatic `__slots__` insertion | Set `PYTHON_PRO_ADD_SLOTS=1`. |
| Force fresh checks after tool or config changes | Set `PYTHON_PRO_NO_CACHE=1` in the process running the checks. |
| Check types | Run the project's type checker explicitly. The default hook uses Ruff. |
| Investigate a failed tool | Check the executable, environment and diagnostic. Repeat the failed check. |

The default pipeline caches clean results by resolved path and exact post-fix bytes.
Fast Ruff checks cannot populate this cache. An explicit linter list bypasses it.
Test behavior at boundaries, including absent, empty, invalid and zero values where
relevant. Run the project's checks and report failures or checks left unrun.
For work on the plugin itself, follow the commands in `AGENTS.md`.
