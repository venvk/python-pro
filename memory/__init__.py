#!/usr/bin/env python3
# memory/__init__.py — PatternStorage for learned error patterns.

from __future__ import annotations

from contextlib import suppress
from datetime import UTC, datetime
from json import dumps, loads
from os import getpid
from pathlib import Path
from typing import Final

# Outside the plugin folder, which every update replaces.
PATTERNS_FILE: Final[Path] = Path.home() / ".cache" / "python-pro" / "patterns.json"


class PatternStorage:
    """Stores and retrieves learned error patterns."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def _as_int(value: object) -> int:
        """Coerce a JSON-loaded value to int."""
        return value if isinstance(value, int) else int(str(value))

    @classmethod
    def _load(cls) -> dict[str, dict[str, object]]:
        """Load patterns; an absent or damaged file counts as no patterns."""
        try:
            data: object = loads(PATTERNS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    @classmethod
    def _save(cls, patterns: dict[str, dict[str, object]]) -> None:
        """Replace the patterns file in one step: several sessions may share it."""
        with suppress(OSError):
            PATTERNS_FILE.parent.mkdir(parents=True, exist_ok=True)
            partial: Path = PATTERNS_FILE.with_suffix(f".{getpid()}.tmp")
            partial.write_text(
                dumps(patterns, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            partial.replace(PATTERNS_FILE)

    @classmethod
    def record_batch(cls, records: list[dict[str, object]]) -> None:
        """Batch-record multiple patterns in one load/save cycle."""
        if not records:
            return
        patterns: dict[str, dict[str, object]] = cls._load()
        now: str = datetime.now(UTC).isoformat()
        rec: dict[str, object]
        for rec in records:
            linter: str = str(rec.get("linter", ""))
            code: str = str(rec.get("code", ""))
            key: str = f"{linter}:{code}"
            entry: dict[str, object]
            if key in patterns:
                entry = patterns[key]
                entry["count"] = cls._as_int(entry["count"]) + 1
                entry["last_seen"] = now
            else:
                entry = {
                    "linter": linter,
                    "code": code,
                    "message": rec.get("message", ""),
                    "fix": rec.get("fix", ""),
                    "count": 1,
                    "first_seen": now,
                    "last_seen": now,
                }
                patterns[key] = entry
        cls._save(patterns)

    @staticmethod
    def get_frequent(min_count: int = 3) -> list[dict[str, object]]:
        """Get patterns seen at least min_count times."""
        patterns: dict[str, dict[str, object]] = PatternStorage._load()
        return [
            entry
            for entry in patterns.values()
            if PatternStorage._as_int(entry["count"]) >= min_count
        ]
