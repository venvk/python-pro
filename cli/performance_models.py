#!/usr/bin/env python3
# cli/performance_models.py
from __future__ import annotations

from dataclasses import dataclass

from cli.profiler import (
    format_bytes,
)


@dataclass(slots=True)
class ImportWeight:
    """Weight analysis for a single import."""

    module: str
    alias: str
    is_stdlib: bool
    estimated_weight: int  # bytes — 0 for stdlib (always loaded)
    line: int

    def __str__(self) -> str:
        origin: str = "stdlib" if self.is_stdlib else "third-party"
        return (
            f"{self.module} as {self.alias}: "
            f"{origin}, ~{format_bytes(self.estimated_weight)}"
        )


@dataclass(slots=True)
class FunctionWeight:
    """AST-based weight analysis for a function."""

    name: str
    line: int
    end_line: int
    args_count: int
    decorators: list[str]
    body_lines: int
    nested_depth: int
    complexity_estimate: int  # rough: branches + loops
    docstring: bool
    annotations_complete: bool
    estimated_weight: str  # human-readable

    def __str__(self) -> str:
        ann: str = "✓" if self.annotations_complete else "✗"
        doc: str = "✓" if self.docstring else "✗"
        return (
            f"{self.name}(L{self.line}-L{self.end_line}): "
            f"args={self.args_count}, body={self.body_lines}L, "
            f"cc≈{self.complexity_estimate}, depth={self.nested_depth}, "
            f"ann={ann}, doc={doc}, ~{self.estimated_weight}"
        )


@dataclass(slots=True)
class ClassWeight:
    """AST-based weight analysis for a class."""

    name: str
    line: int
    end_line: int
    methods: list[FunctionWeight]
    bases: list[str]
    has_slots: bool
    has_init: bool
    body_lines: int
    estimated_weight: str

    def __str__(self) -> str:
        slots: str = "✓" if self.has_slots else "✗"
        return (
            f"{self.name}(L{self.line}-L{self.end_line}): "
            f"{len(self.methods)} methods, {self.body_lines}L, "
            f"slots={slots}, ~{self.estimated_weight}"
        )


@dataclass(slots=True)
class FileProfile:
    """Complete performance profile of a Python file."""

    file: str
    lines: int
    size_bytes: int
    imports: list[ImportWeight]
    functions: list[FunctionWeight]
    classes: list[ClassWeight]
    global_variables: int
    nested_depth_max: int
    total_complexity: int

    @property
    def total_import_weight(self) -> int:
        return sum(i.estimated_weight for i in self.imports)

    @property
    def third_party_count(self) -> int:
        return sum(1 for i in self.imports if not i.is_stdlib)

    def to_compact(self) -> str:
        """Ultra-compact profile."""
        parts: list[str] = []
        parts.append(f"{self.file}: {self.lines}L, {format_bytes(self.size_bytes)}")

        if self.imports:
            tp: int = self.third_party_count
            std: int = len(self.imports) - tp
            imp_w: int = self.total_import_weight
            parts.append(
                f"  imports: {std} stdlib + {tp} third-party (~{format_bytes(imp_w)})"
            )

        if self.functions:
            parts.append(f"  functions: {len(self.functions)}")
            worst: FunctionWeight = max(
                self.functions, key=lambda f: f.complexity_estimate
            )
            if worst.complexity_estimate > 5:
                parts.append(
                    f"    most complex: {worst.name}(cc≈{worst.complexity_estimate})"
                )

        if self.classes:
            parts.append(f"  classes: {len(self.classes)}")
            no_slots: list[ClassWeight] = [c for c in self.classes if not c.has_slots]
            if no_slots:
                names: str = ", ".join(c.name for c in no_slots[:3])
                parts.append(f"    missing __slots__: {names}")

        if self.nested_depth_max > 3:
            parts.append(f"  depth: {self.nested_depth_max} (too deep)")

        return "\n".join(parts)

    def to_actions(self) -> list[str]:
        """Suggested performance actions."""
        actions: list[str] = []

        # Heavy imports.
        heavy: list[ImportWeight] = [
            i for i in self.imports if i.estimated_weight > 100_000
        ]
        if heavy:
            names: str = ", ".join(i.module for i in heavy[:3])
            actions.append(f"Lazy-load heavy imports: {names}")

        # Functions without annotations.
        no_ann: list[FunctionWeight] = [
            f for f in self.functions if not f.annotations_complete
        ]
        if no_ann:
            actions.append(f"Add type annotations to {len(no_ann)} function(s)")

        # Complex functions.
        complex_fns: list[FunctionWeight] = [
            f for f in self.functions if f.complexity_estimate > 8
        ]
        if complex_fns:
            names = ", ".join(f.name for f in complex_fns[:3])
            actions.append(f"Refactor complex functions: {names}")

        # Deep nesting.
        if self.nested_depth_max > 3:
            actions.append(f"Reduce nesting depth (max={self.nested_depth_max})")

        # Classes without __slots__.
        no_slots: list[ClassWeight] = [c for c in self.classes if not c.has_slots]
        if no_slots:
            names = ", ".join(c.name for c in no_slots[:3])
            actions.append(f"Add __slots__ to: {names}")

        return actions
