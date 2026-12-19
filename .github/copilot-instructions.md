# Python Pro rules

Production Python 3.11+ standard. Keep existing behavior and use the smallest change that works.

## Types

- Annotate every parameter, return value, variable and attribute: `x: int = 1`.
- No `Any`, `Optional` or `Union`. Write `str | None`. Narrow `object` before use.
- Parametrize every generic: `list[str]`, never a bare `list`. Use generics when one shape
  serves several types.
- Nest types at most 3 levels deep. Name the inner part with a type alias, dataclass or
  `TypedDict`.

## Imports and files

- Exact names only: `from json import loads`, never `import json` or `from x import *`.
- Imports at the top of the file: standard library, third-party, local.
- Start each file with `#!/usr/bin/env python3`, a path comment such as
  `# package/name.py — Purpose.` and `from __future__ import annotations`.
- 88 characters per line. `snake_case` functions, `PascalCase` classes, `HTTPClient` rather
  than `HttpClient`. `pathlib` over `os.path`.
- One-line imperative docstrings on public classes and functions only.

## Classes and design

- `__slots__` on every class, `@dataclass(slots=True)` for records, `ClassVar` for class
  constants, `UPPER_SNAKE_CASE` for module constants.
- SOLID: one responsibility per class and function, small `Protocol` interfaces, collaborators
  passed in rather than constructed, subclasses that honour their base's contract.
- Composition over inheritance. DRY for knowledge, KISS and YAGNI for everything else: no
  abstraction with a single implementation and a single caller.
- `match/case` for three or more branches. Guard clauses over nesting.

## Correctness

- `is None`, never `== None`. Keep valid zero, `False` and empty values.
- No mutable default arguments. No `assert` outside tests. `Decimal` for money.
- Catch specific exceptions and keep the cause with `raise ... from exc`.

## Concurrency

- `asyncio` for many waits, threads for blocking libraries, `ProcessPoolExecutor` for
  CPU-bound Python, an event loop with a process pool for both. Sequential when nothing is
  gained.
- Never block the event loop. Bound the fan-out, set timeouts, use `TaskGroup`.
- Guard state shared between threads with a lock, or pass it through a bounded queue.

## Libraries

- The library that the user names or the project already uses always wins.
- Otherwise propose the lowest level that fits, in every field: the standard library
  (`socket`, `asyncio` streams, `sqlite3`), then a thin fast package (`httpx`, `asyncpg`,
  `msgspec`), then a toolkit, then a framework or ORM. Say what the choice buys.
- Never hand-write cryptography, TLS, HTTP parsing or SQL escaping.

## Security

- No `eval`, `exec`, `shell=True` or `pickle.loads` on untrusted data.
- `secrets` for tokens, SHA-256 or stronger for hashes, parameterized SQL, `mkstemp`.
- No credentials or machine-specific paths in source.

## Tests

- `pytest` and `pytest-asyncio`. Cover absent, empty, zero, invalid and boundary values, and
  every raised exception.
