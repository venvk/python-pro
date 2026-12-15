#!/usr/bin/env python3
# cli/file_tools.py
from __future__ import annotations

import ast
import difflib
from dataclasses import dataclass, field
from pathlib import Path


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
        """Analyze file for dead code."""
        result = DeadCodeResult(file=file_path)

        # Use vulture for dead code detection.
        try:
            from vulture import Vulture

            v = Vulture()
            v.scan_file(file_path)
            dead = v.get_unused_code()

            for item in dead:
                if item.typ == "import":
                    result.unused_imports.append(item.name)
                elif item.typ in ("function", "method"):
                    result.unused_functions.append(item.name)
                elif item.typ == "class":
                    result.unused_classes.append(item.name)
                elif item.typ == "variable":
                    result.unused_variables.append(item.name)
        except ImportError:
            pass

        # AST-based unreachable code detection.
        try:
            source = Path(file_path).read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for i, stmt in enumerate(node.body):
                        if i > 0 and isinstance(stmt, (ast.Return, ast.Raise)):
                            prev = node.body[i - 1]
                            if isinstance(prev, (ast.Return, ast.Raise)):
                                result.unreachable_code.append(
                                    f"L{stmt.lineno}: unreachable after return/raise"
                                )
        except (OSError, SyntaxError):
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
            import isort

            sorted_source = isort.code(source, profile="black")

            if sorted_source == source:
                return ImportSortResult(file=file_path)

            old_lines = source.splitlines()
            new_lines = sorted_source.splitlines()
            changed = sum(
                1 for a, b in zip(old_lines, new_lines, strict=False) if a != b
            )

            result = ImportSortResult(file=file_path, sorted_count=changed)
            if not dry_run:
                Path(file_path).write_text(sorted_source, encoding="utf-8")

            diff = "\n".join(
                difflib.unified_diff(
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
        """Format file with black."""
        try:
            import subprocess

            args = ["black", "--check", "--quiet", file_path]
            if not dry_run:
                args = ["black", "--quiet", file_path]

            proc = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=30,
            )

            formatted = proc.returncode == 0
            return FormatResult(file=file_path, formatted=not formatted)

        except (subprocess.SubprocessError, OSError):
            return FormatResult(file=file_path)
