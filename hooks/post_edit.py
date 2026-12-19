#!/usr/bin/env python3
# hooks/post_edit.py — PostToolUse hook: smart context provider.

from __future__ import annotations

from pathlib import Path
from sys import path as _sys_path

# Bootstrap: hook scripts run standalone, so put the plugin root on sys.path.
_ROOT: Path = Path(__file__).resolve().parent.parent
_sys_path.insert(0, str(_ROOT))

from os import environ

# Prefer the bundled venv so ruff/black resolve when PATH lacks them.
if (_ROOT / ".venv" / "bin").is_dir():
    environ["PATH"] = f"{_ROOT / '.venv' / 'bin'}:{environ.get('PATH', '')}"

from asyncio import run
from json import dumps, loads
from sys import exit, stdin

from cli.log import get_logger
from cli.runtime import RuntimeExecutor, RuntimeProfile
from cli.smart_context import SmartContext, SmartContextBuilder
from hooks.common import get_target
from memory import PatternStorage

log = get_logger("post_edit")


class PostEditHook:
    """Smart context provider: all checks done, compact output for AI."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def _target(payload: dict[str, object]) -> Path | None:
        """Extract a Python file path from the PostToolUse payload."""
        result = get_target(payload, require_exists=True)
        if result:
            log.info("Target file: %s", result)
        return result

    @staticmethod
    def _remember(ctx: SmartContext) -> None:
        """Count the mistakes found, so later sessions can warn about them."""
        records: list[dict[str, object]] = [
            {"linter": e.linter, "code": e.code, "message": e.message}
            for e in ctx.lint_errors
            if e.code != "TOOL"
        ]
        records.extend(
            {"linter": "python-pro", "code": i.rule, "message": i.message}
            for i in ctx.issues
            if i.rule not in {"syntax", "read"}
        )
        # One edit counts each rule once, however often the file breaks it.
        PatternStorage.record_batch(
            list({(r["linter"], r["code"]): r for r in records}.values())
        )

    @staticmethod
    def _runtime_context(path: Path) -> str:
        """Run the file and capture runtime errors."""
        try:
            profile: RuntimeProfile = RuntimeExecutor.execute_file(
                str(path),
                timeout=5.0,
            )
            if not profile.has_issues:
                return f"  runtime: OK ({profile.execution_time_ms:.1f}ms)"
            return f"  {profile.to_compact()}"
        except Exception as exc:  # noqa: BLE001 - profiling runs arbitrary user code
            log.warning("Runtime execution failed for %s: %s", path, exc)
            return f"  runtime: skipped ({exc})"

    @staticmethod
    async def _inspect(path: Path) -> str:
        """Run all checks, return compact context + actions."""
        # Build context once and extract both compact and actions.
        ctx = await SmartContextBuilder.build(str(path), keep_imports=True)
        compact: str = ctx.to_compact()
        if any(issue.rule in {"syntax", "read"} for issue in ctx.issues):
            return compact
        actions: list[str] = ctx.to_actions()

        PostEditHook._remember(ctx)
        runtime: str = ""
        if environ.get("PYTHON_PRO_RUN_ON_EDIT") == "1":
            runtime = PostEditHook._runtime_context(path)

        # Format output.
        parts: list[str] = []
        if compact:
            parts.append(compact)
        if runtime:
            parts.append(runtime)
        if actions:
            parts.append("  next: " + "; ".join(actions[:4]))
        return "\n".join(parts)

    @staticmethod
    async def run(payload: dict[str, object]) -> int:
        """Hook entry: emit additionalContext only when issues remain."""
        path: Path | None = PostEditHook._target(payload)
        if path is None:
            return 0
        log.info("PostEditHook running for %s", path)
        text: str = await PostEditHook._inspect(path)
        if text:
            log.info("Hook output:\n%s", text)
            print(
                dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "PostToolUse",
                            "additionalContext": text,
                        },
                    }
                )
            )
        else:
            log.info("No issues found for %s", path)
        return 0


def main() -> None:
    """Read the PostToolUse event from stdin and run the hook."""
    log.info("PostEditHook starting")
    try:
        payload: dict[str, object] = loads(stdin.read() or "{}")
    except ValueError:
        log.warning("Failed to parse stdin payload")
        exit(0)
    exit(run(PostEditHook.run(payload)))


if __name__ == "__main__":
    main()
