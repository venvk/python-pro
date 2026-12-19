#!/usr/bin/env python3
# cli/constants.py — Shared constants for python-pro.

from __future__ import annotations

from pathlib import Path
from typing import Final

__all__ = ["IGNORED_DIRS", "PYTHON_EXTENSIONS", "is_ignored", "project_root"]


def project_root(file_path: Path) -> Path:
    """Find the nearest project or stay in the standalone file's directory."""
    path = file_path.resolve()
    for parent in path.parents:
        if any(
            (parent / marker).exists()
            for marker in (".git", "pyproject.toml", "setup.py")
        ):
            return parent
    return path.parent


# Directories to ignore in file scanning.
IGNORED_DIRS: Final[frozenset[str]] = frozenset(
    {
        "venv",
        ".venv",
        "__pycache__",
        "node_modules",
        ".git",
        "dist",
        "build",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        ".eggs",
        "*.egg-info",
        "env",
    }
)

# Never user code, wherever they appear in a path. The remaining names, such as
# "build" or "env", only count below the project root: a project may live in one.
_ALWAYS_IGNORED: Final[frozenset[str]] = IGNORED_DIRS - {"build", "dist", "env"} | {
    "site-packages"
}


def is_ignored(file_path: Path, root: Path | None = None) -> bool:
    """Tell whether a file is generated, installed or cached rather than written."""
    path: Path = file_path.resolve()
    if not _ALWAYS_IGNORED.isdisjoint(path.parts):
        return True
    base: Path = (root or project_root(path)).resolve()
    if not path.is_relative_to(base):
        return False
    return not IGNORED_DIRS.isdisjoint(path.relative_to(base).parts)


# File extensions to scan.
PYTHON_EXTENSIONS: Final[frozenset[str]] = frozenset({".py", ".pyi"})
