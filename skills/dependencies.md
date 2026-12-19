# Dependencies: the lowest level that fits

## Who decides

- The user's explicit choice wins, then what the project already uses. If the user asks for
  a library, use it. Mention a lower-level option once, with its benefit, and move on.
- With no choice made, go down this list and stop at the first level that does the job.
- `check_stdlib` and the edit report suggest alternatives. They are advice, not errors, and
  skip packages declared in `requirements*.txt` or `pyproject.toml`.

## Levels

- Standard library: `socket`, `asyncio` streams, `sqlite3`, `json`, `tomllib`, `zoneinfo`,
  `struct`, `mmap`, `selectors`, `concurrent.futures`, `argparse`, `logging`.
- A thin, maintained package with a small API over a protocol or a C or Rust core:
  `httpx`, `asyncpg`, `msgspec`, `websockets`, `selectolax`, `uvloop`.
- A toolkit: `starlette`, SQLAlchemy Core, `lxml`.
- A framework or ORM: FastAPI, Django, SQLAlchemy ORM, Celery. Choose one when its features
  are needed, not by habit.

## By field

- TCP, UDP and custom protocols: `asyncio` streams or `socket`.
- HTTP client: `httpx`, or `http.client` for one plain request.
- Web service: `starlette`, or FastAPI when validation and OpenAPI are needed.
- Postgres: `asyncpg` with parameterized SQL. An ORM for complex object graphs.
- Local data: `sqlite3` before a database server.
- JSON: `json`, then `msgspec` in hot paths or for typed decoding.
- HTML: `selectolax` or `lxml`. Tables: `csv` or `sqlite3`, then `polars`.
- Background work on one host: `asyncio.Queue` or `concurrent.futures` before a broker.
- Dates: `datetime` with `zoneinfo`. Small CLIs: `argparse`. Mocks: `unittest.mock`.

## Where not to go lower

- Cryptography, TLS, password hashing, HTTP parsing and SQL escaping. Use `cryptography`,
  `ssl`, `argon2-cffi`, a real client and query parameters.
- Code that grows more than it saves. Lower level must bring speed, control or fewer
  dependencies, and the author should be able to say which.

## Adding a package

- Check that it is maintained, typed, async where it does I/O, and has few dependencies.
- Pin it in the project's own file and state in one line why the standard library is not
  enough.
- Libraries constrain with `>=` or `~=`. Applications pin exact versions in a lock file.
- Use one virtual environment per project. Never install into the system Python.
