#!/usr/bin/env python3
# cli/pre_commit.py — Auto-fix BEFORE AI sees the code: the ultimate token saver.

from __future__ import annotations

from dataclasses import dataclass, field
from json import loads
from pathlib import Path
from subprocess import TimeoutExpired, run

from cli.fixer import CodeFixer


@dataclass(slots=True)
class PreCommitResult:
    """Result of pre-commit auto-fix."""

    file: str
    fixed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    original_size: int = 0
    fixed_size: int = 0

    @property
    def has_fixes(self) -> bool:
        return bool(self.fixed)

    @property
    def size_delta(self) -> int:
        return self.fixed_size - self.original_size

    def to_compact(self) -> str:
        if not self.fixed:
            return f"{self.file}: no auto-fixes"
        return (
            f"{self.file}: {len(self.fixed)} auto-fix(es) [{self.size_delta:+d} bytes]"
        )

    def to_diff_summary(self) -> str:
        if not self.fixed:
            return ""
        return "\n".join(f"  {f}" for f in self.fixed)


class PreCommitFixer:
    """Run all auto-fixers BEFORE AI edits the code."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def _apply(
        file_path: str, dry_run: bool, commands: list[list[str]]
    ) -> PreCommitResult:
        path = Path(file_path)
        result = PreCommitResult(file=file_path)
        try:
            original = source = path.read_bytes()
            result.original_size = result.fixed_size = len(original)
            compile(source, file_path, "exec", dont_inherit=True)
            changes: list[str] = []
            for command in commands:
                proc = run(
                    [*command, "--stdin-filename", file_path, "-"],
                    input=source,
                    capture_output=True,
                    timeout=30,
                )
                if proc.returncode and not (
                    command[0] == "ruff" and proc.returncode == 1
                ):
                    error = proc.stderr.decode(errors="replace").strip()
                    result.errors.append(f"{command[0]}: {error or proc.returncode}")
                    return result
                if proc.stdout != source:
                    compile(proc.stdout, file_path, "exec", dont_inherit=True)
                    source = proc.stdout
                    changes.append(f"updated by {command[0]}")
            if source != original:
                if not dry_run:
                    if path.read_bytes() != original:
                        result.errors.append("file changed during formatting")
                        return result
                    path.write_bytes(source)
                result.fixed = changes
                result.fixed_size = len(source)
        except (OSError, SyntaxError, ValueError, TimeoutExpired) as exc:
            result.errors.append(str(exc))
        return result

    @staticmethod
    def fix_all(file_path: str, dry_run: bool = True) -> PreCommitResult:
        """Preview or apply Ruff corrections followed by Black."""
        return PreCommitFixer._apply(
            file_path, dry_run, [CodeFixer._ruff_cmd(file_path), list(CodeFixer._BLACK)]
        )

    @staticmethod
    def fix_imports(file_path: str, dry_run: bool = True) -> PreCommitResult:
        """Remove unused imports and sort the rest."""
        return PreCommitFixer._apply(
            file_path,
            dry_run,
            [["ruff", "check", "--fix", "--select=F401,I", "--quiet"]],
        )

    @staticmethod
    def fix_format(file_path: str, dry_run: bool = True) -> PreCommitResult:
        """Preview or apply Black formatting."""
        return PreCommitFixer._apply(file_path, dry_run, [list(CodeFixer._BLACK)])

    @staticmethod
    def fix_security(file_path: str, dry_run: bool = True) -> PreCommitResult:
        """Report Bandit findings for manual review."""
        result = PreCommitResult(file=file_path)
        try:
            result.original_size = result.fixed_size = Path(file_path).stat().st_size
            proc = run(
                ["bandit", "-q", "-f", "json", file_path],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if proc.returncode not in (0, 1):
                result.errors.append(proc.stderr or "Bandit failed")
            else:
                report = loads(proc.stdout)
                result.errors.extend(str(item) for item in report.get("errors", []))
                result.skipped.extend(
                    f"line {item['line_number']} [{item['test_id']}] "
                    f"{item['issue_text']}"
                    for item in report["results"]
                )
        except (OSError, ValueError, TimeoutExpired, KeyError) as exc:
            result.errors.append(str(exc))
        return result

    @staticmethod
    def batch_fix(
        file_paths: list[str],
        dry_run: bool = True,
    ) -> list[PreCommitResult]:
        """Fix multiple files."""
        return [PreCommitFixer.fix_all(fp, dry_run=dry_run) for fp in file_paths]
