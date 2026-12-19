#!/usr/bin/env python3
# cli/file_tools.py
from __future__ import annotations

from dataclasses import dataclass, field
from difflib import unified_diff
from pathlib import Path
from subprocess import run

from vulture import Vulture

from cli.codegraph import project_files
from cli.constants import project_root


@dataclass(slots=True)
class DeadCodeResult:
    """Result of dead code analysis."""

    file: str
    unused_imports: list[str] = field(default_factory=list)
    unused_functions: list[str] = field(default_factory=list)
    unused_classes: list[str] = field(default_factory=list)
    unused_variables: list[str] = field(default_factory=list)
    unreachable_code: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return (
            len(self.unused_imports)
            + len(self.unused_functions)
            + len(self.unused_classes)
            + len(self.unused_variables)
            + len(self.unreachable_code)
        )

    def to_compact(self) -> str:
        if self.total == 0:
            return f"{self.file}: no dead code"
        parts = [f"{self.file}: {self.total} dead code items"]
        if self.unused_imports:
            parts.append(f"  imports: {', '.join(self.unused_imports[:5])}")
        if self.unused_functions:
            parts.append(f"  functions: {', '.join(self.unused_functions[:5])}")
        if self.unused_classes:
            parts.append(f"  classes: {', '.join(self.unused_classes[:5])}")
        if self.unused_variables:
            parts.append(f"  variables: {', '.join(self.unused_variables[:5])}")
        if self.unreachable_code:
            parts.append(f"  unreachable: {len(self.unreachable_code)} lines")
        return "\n".join(parts)


class DeadCodeAnalyzer:
    """Find dead code using vulture + AST analysis."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def analyze(file_path: str) -> DeadCodeResult:
        """Find code in a file that nothing in its project uses."""
        target: Path = Path(file_path).resolve()
        result = DeadCodeResult(file=file_path)
        # Scan the whole project: a function used only by another module is alive.
        finder = Vulture()
        finder.scavenge([target, *project_files(project_root(target))])
        for item in finder.get_unused_code():
            if Path(item.filename).resolve() != target:
                continue
            label: str = f"{item.name} (L{item.first_lineno})"
            match item.typ:
                case "import":
                    result.unused_imports.append(label)
                case "function" | "method" | "property":
                    result.unused_functions.append(label)
                case "class":
                    result.unused_classes.append(label)
                case "variable" | "attribute":
                    result.unused_variables.append(label)
                case "unreachable_code":
                    result.unreachable_code.append(label)
                case _:
                    pass
        return result


@dataclass(slots=True)
class ImportSortResult:
    """Result of import sorting."""

    file: str
    sorted_count: int = 0
    diff: str = ""

    def to_compact(self) -> str:
        if self.sorted_count == 0:
            return f"{self.file}: imports already sorted"
        return f"{self.file}: {self.sorted_count} import(s) sorted"


class ImportSorter:
    """Sort imports using isort."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def sort(file_path: str, dry_run: bool = True) -> ImportSortResult:
        """Sort imports in file."""
        try:
            source = Path(file_path).read_text(encoding="utf-8", errors="replace")
            from isort import code

            sorted_source = code(source, profile="black")

            if sorted_source == source:
                return ImportSortResult(file=file_path)

            old_lines = source.splitlines()
            new_lines = sorted_source.splitlines()
            old_lines_set: set[str] = set(old_lines)
            changed = sum(line not in old_lines_set for line in new_lines) or 1

            result = ImportSortResult(file=file_path, sorted_count=changed)
            if not dry_run:
                Path(file_path).write_text(sorted_source, encoding="utf-8")

            diff = "\n".join(
                unified_diff(
                    source.splitlines(keepends=True),
                    sorted_source.splitlines(keepends=True),
                    fromfile=f"a/{file_path}",
                    tofile=f"b/{file_path}",
                )
            )
            result.diff = diff

            return result
        except ImportError:
            return ImportSortResult(file=file_path)


@dataclass(slots=True)
class FormatResult:
    """Result of code formatting."""

    file: str
    formatted: bool = False
    diff: str = ""

    def to_compact(self) -> str:
        if not self.formatted:
            return f"{self.file}: already formatted"
        return f"{self.file}: formatted"


class CodeFormatter:
    """Format code using black."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def format(file_path: str, dry_run: bool = True) -> FormatResult:
        """Format file with black, or preview whether it would change."""
        path: Path = Path(file_path)
        before: bytes = path.read_bytes()
        proc = run(
            ["black", "--quiet", "--stdin-filename", file_path, "-"],
            input=before,
            capture_output=True,
            timeout=30,
        )
        if proc.returncode:
            detail: str = proc.stderr.decode(errors="replace").strip()
            raise ValueError(f"black failed: {detail or proc.returncode}")
        changed: bool = proc.stdout != before
        if changed and not dry_run:
            path.write_bytes(proc.stdout)
        return FormatResult(file=file_path, formatted=changed)
