#!/usr/bin/env python3
# cli/constants.py — Shared constants for python-pro.

from __future__ import annotations

from pathlib import Path
from typing import Final

__all__ = ["IGNORED_DIRS", "PYTHON_EXTENSIONS", "project_root"]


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

# File extensions to scan.
PYTHON_EXTENSIONS: Final[frozenset[str]] = frozenset({".py", ".pyi"})
