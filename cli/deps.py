#!/usr/bin/env python3
# cli/deps.py — Suggest the standard library or a lower-level package.

from __future__ import annotations

from ast import Import, ImportFrom, Module, parse, walk
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from re import MULTILINE, Pattern, compile
from typing import Final

from cli.constants import project_root

_STDLIB_INSTEAD: Final[dict[str, str]] = {
    "pytz": "zoneinfo (3.9+)",
    "toml": "tomllib (3.11+, reading)",
    "simplejson": "json",
    "ujson": "json",
    "dateutil": "datetime (for simple parsing/formatting)",
    "six": "drop it (Python 3 only)",
    "pathlib2": "pathlib",
    "mock": "unittest.mock",
    "attr": "dataclasses (for simple records)",
    "attrs": "dataclasses (for simple records)",
    "click": "argparse (for simple CLIs)",
    "typer": "argparse (for simple CLIs)",
    "arrow": "datetime with zoneinfo",
    "pendulum": "datetime with zoneinfo",
    "loguru": "logging",
    "dotenv": "os.environ",
    "sh": "subprocess",
    "plumbum": "subprocess",
    "decorator": "functools.wraps",
    "more_itertools": "itertools + custom (check if builtin suffices)",
}

# Packages with a lower-level, faster or asynchronous equivalent in the same field.
_LOWER_LEVEL: Final[dict[str, str]] = {
    # Network
    "requests": "httpx (async, typed), or socket / asyncio streams for a raw protocol",
    "aiohttp": "httpx (async, typed), or asyncio streams for a raw protocol",
    "urllib3": "httpx, or http.client for one plain request",
    "pycurl": "httpx (async, typed)",
    "socketio": "websockets, or asyncio streams",
    "paramiko": "asyncssh (async)",
    "boto3": "aiobotocore (async), or httpx with signed requests",
    "flask": "starlette or fastapi with uvicorn (async, typed)",
    "tornado": "starlette or fastapi with uvicorn (async, typed)",
    # Data stores
    "sqlalchemy": "asyncpg / sqlite3 with plain SQL when an ORM is not needed",
    "peewee": "asyncpg / sqlite3 with plain SQL",
    "tortoise": "asyncpg with plain SQL",
    "psycopg2": "asyncpg (binary protocol, async)",
    "pymysql": "asyncmy (Cython, async)",
    "MySQLdb": "asyncmy (Cython, async)",
    # Data formats
    "marshmallow": "msgspec (C, typed)",
    "pickle": "msgspec or json (unpickling untrusted data runs code)",
    "bs4": "selectolax or lxml (C parsers)",
    "pandas": "csv or sqlite3 for simple tables, polars for large ones",
    # Concurrency
    "gevent": "asyncio",
    "eventlet": "asyncio",
    "joblib": "concurrent.futures.ProcessPoolExecutor",
    "celery": "asyncio.Queue or concurrent.futures when one host is enough",
}

# Import names that differ from the name on PyPI.
_PYPI_NAMES: Final[dict[str, str]] = {
    "MySQLdb": "mysqlclient",
    "attr": "attrs",
    "bs4": "beautifulsoup4",
    "dateutil": "python_dateutil",
    "dotenv": "python_dotenv",
    "socketio": "python_socketio",
    "tortoise": "tortoise_orm",
}
# Package names open a line or a quoted string in requirements and pyproject files.
_DECLARED: Final[Pattern[str]] = compile(
    r"""(?:^\s*|["'])([A-Za-z][\w.-]*)""", MULTILINE
)


@dataclass(slots=True)
class DependencyFinding:
    """A third-party import with a stdlib or safer/faster async alternative."""

    line: int
    module: str
    suggestion: str
    rule: str


class StdlibFirstChecker:
    """Flags third-party imports replaceable by stdlib or a safer async library."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def _root(module: str) -> str:
        """Return the top-level package of a dotted module path."""
        return module.split(".", 1)[0]

    @classmethod
    def _classify(cls, root: str, line: int, out: list[DependencyFinding]) -> None:
        """Append a finding if the package has a known better alternative."""
        if root in _STDLIB_INSTEAD:
            out.append(
                DependencyFinding(line, root, _STDLIB_INSTEAD[root], "stdlib-first"),
            )
        elif root in _LOWER_LEVEL:
            out.append(
                DependencyFinding(line, root, _LOWER_LEVEL[root], "lower-level"),
            )

    @classmethod
    def _check(cls, node: object, out: list[DependencyFinding]) -> None:
        """Append findings for an import node touching a replaceable package."""
        match node:
            case Import():
                alias: object
                for alias in node.names:
                    cls._classify(cls._root(alias.name), node.lineno, out)
            case ImportFrom() if node.module is not None:
                cls._classify(cls._root(node.module), node.lineno, out)
            case _:
                pass

    @staticmethod
    def _declared(root: Path) -> set[str]:
        """Names listed as dependencies in the project's own files."""
        names: set[str] = set()
        for path in (*root.glob("requirements*.txt"), root / "pyproject.toml"):
            with suppress(OSError, UnicodeDecodeError):
                text: str = path.read_text(encoding="utf-8")
                names.update(_DECLARED.findall(text))
        return {name.lower().replace("-", "_") for name in names}

    @classmethod
    def findings(
        cls, file_path: str, tree: Module | None = None
    ) -> list[DependencyFinding]:
        """Structured stdlib-first / lower-level findings (empty if clean)."""
        if tree is None:
            path: Path = Path(file_path)
            try:
                tree = parse(path.read_text(encoding="utf-8"), str(path))
            except (OSError, SyntaxError):
                return []
        out: list[DependencyFinding] = []
        node: object
        for node in walk(tree):
            cls._check(node, out)
        if out:
            # A library the project has already chosen is not up for debate.
            chosen: set[str] = cls._declared(project_root(Path(file_path)))
            out = [
                finding
                for finding in out
                if _PYPI_NAMES.get(finding.module, finding.module).lower() not in chosen
            ]
        out.sort(key=lambda f: f.line)
        return out

    @classmethod
    def check(cls, file_path: str) -> str:
        """Report third-party imports replaceable by stdlib or a safer async library."""
        findings: list[DependencyFinding] = cls.findings(file_path)
        if not findings:
            return f"{file_path}: dependencies OK"
        lines: list[str] = [f"{file_path}: {len(findings)} dependency suggestion(s)"]
        finding: DependencyFinding
        for finding in findings:
            lines.append(
                f"  line {finding.line} [{finding.rule}] "
                f"{finding.module}: consider {finding.suggestion}",
            )
        return "\n".join(lines)
