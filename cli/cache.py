#!/usr/bin/env python3
# cli/cache.py — Cache clean checks by source content.

from __future__ import annotations

from ast import Module, parse
from contextlib import suppress
from hashlib import blake2b
from json import dumps, loads
from os import environ
from pathlib import Path
from shutil import which
from sys import version_info
from tempfile import gettempdir

_CACHE_DIR: Path = Path(gettempdir()) / "python-pro-cache"
_PERSISTENT_DIR: Path = Path.home() / ".cache" / "python-pro"


def _cache_dir() -> Path:
    """Use persistent dir if available, fall back to temp."""
    try:
        _PERSISTENT_DIR.mkdir(parents=True, exist_ok=True)
        return _PERSISTENT_DIR
    except OSError:
        _CACHE_DIR.mkdir(parents=True, exist_ok=True)
        return _CACHE_DIR


class SemanticCache:
    """Skip unchanged files after a clean full pass."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def enabled() -> bool:
        """Whether caching is on (env PYTHON_PRO_NO_CACHE=1 disables it)."""
        return environ.get("PYTHON_PRO_NO_CACHE", "0") == "0"

    @staticmethod
    def ast_hash(file_path: str) -> str:
        """Hash exact bytes because headers, formatting and noqa affect results."""
        try:
            return blake2b(Path(file_path).read_bytes(), digest_size=16).hexdigest()
        except OSError:
            return ""

    @staticmethod
    def parse_tree(file_path: str) -> Module | None:
        """Parse file and return AST tree, or None on error."""
        try:
            return parse(Path(file_path).read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            return None

    @staticmethod
    def is_clean(file_path: str, ast_hash: str) -> bool:
        """True when this exact structure was previously recorded as residue-free."""
        if not ast_hash or not SemanticCache.enabled():
            return False
        entry: dict[str, object] = SemanticCache._load(file_path)
        return entry.get("hash") == ast_hash and entry.get("clean") is True

    @staticmethod
    def mark_clean(file_path: str, ast_hash: str) -> None:
        """Record that this structure produced zero residue."""
        if ast_hash and SemanticCache.enabled():
            SemanticCache._store(file_path, {"hash": ast_hash, "clean": True})

    @staticmethod
    def _key_path(file_path: str) -> Path:
        path = Path(file_path).resolve()
        parts = [
            "pipeline-v2",
            str(path),
            str(version_info[:3]),
            environ.get("PYTHON_PRO_UNSAFE_FIXES", "0"),
            environ.get("PYTHON_PRO_ADD_SLOTS", "0"),
        ]
        for tool in ("ruff", "black"):
            binary = which(tool)
            parts.append(str(binary))
            if binary:
                with suppress(OSError):
                    parts.append(str(Path(binary).stat().st_mtime_ns))
        for directory in path.parents:
            for config_name in ("pyproject.toml", "ruff.toml", ".ruff.toml"):
                config = directory / config_name
                with suppress(OSError):
                    parts.extend((str(config), str(config.stat().st_mtime_ns)))
        key = "\0".join(parts).encode()
        name: str = blake2b(key, digest_size=8).hexdigest()
        return _cache_dir() / f"{name}.json"

    @staticmethod
    def _load(file_path: str) -> dict[str, object]:
        try:
            data: object = loads(
                SemanticCache._key_path(file_path).read_text(encoding="utf-8")
            )
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    @staticmethod
    def _store(file_path: str, data: dict[str, object]) -> None:
        with suppress(OSError):
            SemanticCache._key_path(file_path).write_text(dumps(data))
