#!/usr/bin/env python3
# cli/linters.py — Run linters in parallel and collect results.

from __future__ import annotations

from asyncio import (
    Semaphore,
    create_subprocess_exec,
    gather,
)
from asyncio import (
    subprocess as async_subprocess,
)
from contextlib import suppress
from pathlib import Path
from re import sub
from tomllib import loads
from typing import Final

from cli.models import LinterResult, LintError
from cli.parser import parse_output
from cli.process import communicate

__all__ = ["LINTER_COMMANDS", "run_linters", "run_linters_batch"]

LINTER_COMMANDS: Final[dict[str, list[str]]] = {
    "ruff": ["ruff", "check", "--output-format=concise"],
    # Ruff and Black own line length and slice spacing.
    "flake8": ["flake8", "--extend-ignore=E203,E501,E701,W503"],
    "mypy": ["mypy"],
    "pylint": ["pylint", "--disable=C0114,C0115,C0116"],
    "pyright": ["pyright"],
    # One file cannot show whether a public name is used elsewhere.
    "vulture": ["vulture", "--min-confidence=80"],
    "black": ["black", "--check"],
    "isort": ["isort", "--check-only", "--profile=black"],
}

LINTERS: Final[list[str]] = list(LINTER_COMMANDS.keys())
_TIMEOUT_SECONDS: Final[int] = 60
_RUFF_DEFAULTS: Final[Path] = Path(__file__).resolve().parent / "ruff_defaults.toml"


def ruff_config_args(file_path: str) -> list[str]:
    """Use the plugin's Ruff settings when the project has none of its own."""
    for folder in Path(file_path).resolve().parents:
        if (folder / "ruff.toml").is_file() or (folder / ".ruff.toml").is_file():
            return []
        with suppress(OSError, ValueError):
            settings = loads((folder / "pyproject.toml").read_text(encoding="utf-8"))
            if "ruff" in settings.get("tool", {}):
                return []
    return ["--config", str(_RUFF_DEFAULTS)]


def _failure(linter: str, path: str, message: str) -> LinterResult:
    error = LintError(path, 0, 0, "TOOL", message, linter)
    return LinterResult(
        linter=linter, success=False, errors=[error], raw_output=message
    )


class LinterRunner:
    """Runs linters in parallel and collects results."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    async def _run_single(
        linter: str,
        cmd: list[str],
        file_path: str,
    ) -> LinterResult:
        """Run a single linter on a file."""
        if not cmd:
            return _failure(linter, file_path, f"Unknown linter: {linter}")
        try:
            proc = await create_subprocess_exec(
                *cmd,
                *(ruff_config_args(file_path) if linter == "ruff" else []),
                file_path,
                stdout=async_subprocess.PIPE,
                stderr=async_subprocess.PIPE,
            )
            stdout_bytes: bytes
            stderr_bytes: bytes
            stdout_bytes, stderr_bytes = await communicate(
                proc, timeout=_TIMEOUT_SECONDS
            )
            stdout: str = stdout_bytes.decode(errors="replace")
            stderr: str = stderr_bytes.decode(errors="replace")
            output = sub(r"\x1b\[[0-9;]*m", "", stdout + "\n" + stderr).strip()
            errors = parse_output(linter, output, file_path)
            if proc.returncode and not errors:
                detail = (stderr.strip() or stdout.strip() or "no output").splitlines()[
                    0
                ]
                return _failure(
                    linter,
                    file_path,
                    f"{linter} exited {proc.returncode}: {detail[:300]}",
                )
            return LinterResult(
                linter=linter,
                success=proc.returncode == 0,
                errors=errors,
            )
        except FileNotFoundError:
            return _failure(linter, file_path, f"{linter} not installed")
        except TimeoutError:
            return _failure(linter, file_path, f"{linter} timed out")
        except OSError as exc:
            return _failure(linter, file_path, str(exc))


async def run_linters(
    file_path: str,
    linters: list[str] | None = None,
) -> list[LinterResult]:
    """Run all linters on a file in parallel."""
    target: list[str] = linters or LINTERS
    tasks = [
        LinterRunner._run_single(name, LINTER_COMMANDS.get(name, []), file_path)
        for name in target
    ]
    return list(await gather(*tasks))


async def run_linters_batch(
    file_paths: list[str],
    linters: list[str] | None = None,
) -> dict[str, list[LinterResult]]:
    """Run linters on multiple files concurrently with bounded parallelism."""

    limit = Semaphore(8)

    async def _limited(fp: str) -> tuple[str, list[LinterResult]]:
        async with limit:
            return fp, await run_linters(fp, linters)

    pairs: list[tuple[str, list[LinterResult]]] = list(
        await gather(*(_limited(fp) for fp in file_paths))
    )
    return dict(pairs)
