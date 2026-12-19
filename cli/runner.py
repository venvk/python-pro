#!/usr/bin/env python3
# cli/runner.py — Run the project's pytest suite for a target and summarise it.

from __future__ import annotations

from asyncio import create_subprocess_exec
from asyncio.subprocess import PIPE, Process
from os import environ, pathsep
from pathlib import Path
from shutil import which
from sys import executable
from typing import Final

from cli.constants import project_root

_TAIL_LINES: Final[int] = 25
_VENVS: Final[tuple[str, ...]] = (".venv", "venv")


def _find_python(root: Path) -> str:
    """Return the interpreter that has the project's own dependencies."""
    candidates: list[Path] = [root / name / "bin" / "python" for name in _VENVS]
    active: str = environ.get("VIRTUAL_ENV", "")
    if active:
        candidates.append(Path(active) / "bin" / "python")
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return which("python3", path=_path_without_plugin()) or executable


def _path_without_plugin() -> str:
    """Drop the plugin's environment from PATH: it has no project packages."""
    own: str = str(Path(executable).parent)
    entries: list[str] = environ.get("PATH", "").split(pathsep)
    return pathsep.join(entry for entry in entries if entry != own)


def _project_env() -> dict[str, str]:
    """Copy the environment without the plugin's packages on the import path."""
    own: str = str(Path(__file__).resolve().parent.parent)
    paths: list[str] = environ.get("PYTHONPATH", "").split(pathsep)
    kept: str = pathsep.join(path for path in paths if path and path != own)
    return {**environ, "PYTHONPATH": kept}


class TestRunner:
    """Runs pytest on a file or directory and returns a compact summary."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    async def run(target: str, expression: str | None = None) -> str:
        """Run pytest on target (optional -k expression); return summary text."""
        path: Path = Path(target).resolve()
        if not path.exists():
            return f"{target}: path not found"

        # project_root() starts at the parent, so give it an entry inside a directory.
        root: Path = project_root(path / "_" if path.is_dir() else path)
        args: list[str] = ["-m", "pytest", "-q", "--no-header", str(path)]
        if expression:
            args.extend(["-k", expression])

        proc: Process = await create_subprocess_exec(
            _find_python(root),
            *args,
            stdout=PIPE,
            stderr=PIPE,
            cwd=root,
            env=_project_env(),
        )
        out: bytes
        err: bytes
        out, err = await proc.communicate()

        text: str = (
            out.decode("utf-8", "replace") + err.decode("utf-8", "replace")
        ).strip()
        lines: list[str] = text.splitlines()
        tail: list[str] = lines[-_TAIL_LINES:] if len(lines) > _TAIL_LINES else lines
        status: str = (
            "passed" if proc.returncode == 0 else f"failed (exit {proc.returncode})"
        )
        return f"pytest {target}: {status}\n" + "\n".join(tail)
