#!/usr/bin/env python3
# hooks/user_prompt.py — Surface the python-pro standard on relevant prompts.

from __future__ import annotations

from pathlib import Path
from sys import path as _sys_path

# Bootstrap: hook scripts run standalone, so put the plugin root on sys.path.
_ROOT: Path = Path(__file__).resolve().parent.parent
_sys_path.insert(0, str(_ROOT))

from json import dumps, loads
from re import IGNORECASE, Pattern, compile
from sys import exit, stdin
from typing import Final

from memory import PatternStorage

# Words that only Python work uses. "async" or "annotation" also fit other languages.
_TRIGGER: Final[Pattern[str]] = compile(
    r"\b(?:python3?|asyncio|fastapi|sqlalchemy|pydantic|pytest|mypy|pyright|ruff"
    r"|httpx|asyncpg|django|dataclass(?:es)?|питон\w*|пайтон\w*)\b|\w\.pyi?\b",
    IGNORECASE,
)
_STANDARD: Final[str] = (
    "python-pro standard in effect. Types: annotate every parameter, return value "
    "and attribute; no Any/Optional, use X | None; parametrize generics (list[str], "
    "not list); nest types at most 3 levels, then name them. Classes: __slots__ on "
    "every class, dataclass(slots=True) for records, ClassVar for constants. "
    "Imports: exact names only (from json import loads). Design: one responsibility "
    "per function and class, depend on Protocols passed in, composition over "
    "inheritance. match/case for 3+ branches, specific exceptions, Decimal for "
    "money. Concurrency: asyncio for many waits, threads for blocking libraries, "
    "processes for CPU work; always bounded, with timeouts. Libraries, in every "
    "field: what the user or the project chose wins. Otherwise propose the lowest "
    "level that fits the task and say why: standard library (socket, asyncio "
    "streams, sqlite3) first, then thin fast packages (httpx, asyncpg, msgspec) "
    "before frameworks. Verify with the python-pro tools validate_file and "
    "lint_file."
)


class UserPromptHook:
    """Injects the python-pro standard when a prompt looks Python-related."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def _as_int(value: object) -> int:
        """Coerce a stored count to int."""
        return value if isinstance(value, int) else 0

    @staticmethod
    def _is_relevant(prompt: str) -> bool:
        """True when the prompt mentions Python work."""
        return _TRIGGER.search(prompt) is not None

    @classmethod
    def _patterns_note(cls) -> str:
        """A short note of the most frequent recorded mistakes, if any."""
        frequent: list[dict[str, object]] = PatternStorage.get_frequent(2)
        if not frequent:
            return ""
        top: list[dict[str, object]] = sorted(
            frequent,
            key=lambda e: -cls._as_int(e["count"]),
        )[:3]
        items: list[str] = [f"{e['linter']} {e['code']}" for e in top]
        return " Recurring issues to avoid: " + ", ".join(items) + "."

    @classmethod
    def run(cls, payload: dict[str, object]) -> int:
        """Emit additionalContext when the prompt is Python-related."""
        prompt: object = payload.get("prompt", "")
        if not isinstance(prompt, str) or not cls._is_relevant(prompt):
            return 0
        context: str = _STANDARD + cls._patterns_note()
        print(
            dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "UserPromptSubmit",
                        "additionalContext": context,
                    },
                }
            )
        )
        return 0


def main() -> None:
    """Read the UserPromptSubmit event from stdin and run the hook."""
    try:
        payload: dict[str, object] = loads(stdin.read() or "{}")
    except ValueError:
        exit(0)
    exit(UserPromptHook.run(payload))


if __name__ == "__main__":
    main()
