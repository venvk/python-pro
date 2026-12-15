#!/usr/bin/env python3
# cli/validation_rules.py
from __future__ import annotations

from ast import (
    AST,
    AnnAssign,
    Assert,
    AsyncFunctionDef,
    Call,
    ClassDef,
    Compare,
    Constant,
    Dict,
    Eq,
    ExceptHandler,
    Expr,
    FunctionDef,
    Import,
    ImportFrom,
    List,
    Module,
    Name,
    NotEq,
    Raise,
    Set,
    dump,
    expr,
    iter_child_nodes,
    stmt,
    walk,
)
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

__all__ = ["ValidationIssue", "ValidationReport", "ValidationRules"]


@dataclass(slots=True)
class ValidationIssue:
    """Single validation issue."""

    file: str
    line: int
    rule: str
    message: str
    severity: str = "error"


@dataclass(slots=True)
class ValidationReport:
    """Validation report for a file."""

    file: str
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        """Count of errors."""
        return sum(1 for i in self.issues if i.severity == "error")

    @property
    def warning_count(self) -> int:
        """Count of warnings."""
        return sum(1 for i in self.issues if i.severity == "warning")


class ValidationRules:
    """Check control flow, error handling and function bodies."""

    __slots__ = ()
    MAX_FUNCTION_STATEMENTS: ClassVar[int] = 60
    MIN_DUPLICATE_STATEMENTS: ClassVar[int] = 3

    @staticmethod
    def _check_comparisons(tree: Module, report: ValidationReport) -> None:
        """Flag '== None'/'!= None' and '== True/False' comparisons."""
        for node in walk(tree):
            if not isinstance(node, Compare):
                continue
            if not any(isinstance(op, (Eq, NotEq)) for op in node.ops):
                continue
            operands: list[expr] = [node.left, *node.comparators]
            operand: expr
            for operand in operands:
                if not isinstance(operand, Constant):
                    continue
                if operand.value is None:
                    report.issues.append(
                        ValidationIssue(
                            file=report.file,
                            line=node.lineno,
                            rule="none_comparison",
                            message="Compare to None with 'is'/'is not', not '=='/'!='",
                            severity="error",
                        )
                    )
                    break
                if operand.value is True or operand.value is False:
                    report.issues.append(
                        ValidationIssue(
                            file=report.file,
                            line=node.lineno,
                            rule="bool_comparison",
                            message=(
                                "Test the value directly; drop '== True'/'== False'"
                            ),
                            severity="warning",
                        )
                    )
                    break

    @staticmethod
    def _check_mutable_defaults(
        tree: Module,
        report: ValidationReport,
    ) -> None:
        """Flag mutable default arguments (list/dict/set literal or call)."""
        for node in walk(tree):
            if not isinstance(node, (FunctionDef, AsyncFunctionDef)):
                continue
            default: expr | None
            for default in (*node.args.defaults, *node.args.kw_defaults):
                if default is None:
                    continue
                is_literal: bool = isinstance(
                    default,
                    (List, Dict, Set),
                )
                is_factory: bool = (
                    isinstance(default, Call)
                    and isinstance(default.func, Name)
                    and default.func.id in {"list", "dict", "set"}
                )
                if is_literal or is_factory:
                    report.issues.append(
                        ValidationIssue(
                            file=report.file,
                            line=node.lineno,
                            rule="mutable_default",
                            message=(
                                f"Mutable default in {node.name}(); use None and "
                                f"initialise in the body"
                            ),
                            severity="error",
                        )
                    )

    @staticmethod
    def _check_bare_except(tree: Module, report: ValidationReport) -> None:
        """Flag bare 'except:' clauses."""
        for node in walk(tree):
            if isinstance(node, ExceptHandler) and node.type is None:
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=node.lineno,
                        rule="bare_except",
                        message="Bare 'except:'; catch a specific exception type",
                        severity="error",
                    )
                )

    @staticmethod
    def _check_wildcard_imports(
        tree: Module,
        report: ValidationReport,
    ) -> None:
        """Flag wildcard 'from x import *' imports."""
        for node in walk(tree):
            if not isinstance(node, ImportFrom):
                continue
            if any(alias.name == "*" for alias in node.names):
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=node.lineno,
                        rule="wildcard_import",
                        message="Wildcard import; bind exact names instead",
                        severity="warning",
                    )
                )

    @staticmethod
    def _own_statement_count(node: AST) -> int:
        """Count statements node owns, NOT those inside nested def/class bodies.

        Recurses through compound statements and match/case arms, but treats a
        nested function or class as a single statement (its body is its own).
        """
        total: int = 0
        child: AST
        for child in iter_child_nodes(node):
            if isinstance(
                child,
                (FunctionDef, AsyncFunctionDef, ClassDef),
            ):
                total += 1
                continue
            if isinstance(child, stmt):
                total += 1
            total += ValidationRules._own_statement_count(child)
        return total

    @staticmethod
    def _check_function_length(
        tree: Module,
        report: ValidationReport,
    ) -> None:
        """Flag functions too long to be a single logical action."""
        for node in walk(tree):
            if not isinstance(node, (FunctionDef, AsyncFunctionDef)):
                continue
            statements: int = ValidationRules._own_statement_count(node)
            if statements > ValidationRules.MAX_FUNCTION_STATEMENTS:
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=node.lineno,
                        rule="function_length",
                        message=(
                            f"{node.name}() has {statements} statements; split it "
                            f"into single-purpose helpers"
                        ),
                        severity="warning",
                    )
                )

    @staticmethod
    def _check_duplicate_functions(
        tree: Module,
        report: ValidationReport,
    ) -> None:
        """Flag duplicate function bodies, comparing only within one scope (DRY)."""
        ValidationRules._dup_in_scope(tree.body, report)
        for node in walk(tree):
            if isinstance(node, ClassDef):
                ValidationRules._dup_in_scope(node.body, report)

    @staticmethod
    def _dup_in_scope(
        body: list[stmt],
        report: ValidationReport,
    ) -> None:
        """Flag functions in a single scope whose bodies are byte-identical."""
        seen: dict[str, str] = {}
        node: stmt
        for node in body:
            if not isinstance(node, (FunctionDef, AsyncFunctionDef)):
                continue
            stmts: list[stmt] = [
                stmt
                for stmt in node.body
                if not (isinstance(stmt, Expr) and isinstance(stmt.value, Constant))
            ]
            if len(stmts) < ValidationRules.MIN_DUPLICATE_STATEMENTS:
                continue
            key: str = "".join(dump(stmt, annotate_fields=False) for stmt in stmts)
            first: str | None = seen.get(key)
            if first is None:
                seen[key] = node.name
                continue
            report.issues.append(
                ValidationIssue(
                    file=report.file,
                    line=node.lineno,
                    rule="duplicate_code",
                    message=(
                        f"{node.name}() body duplicates {first}(); unify into a "
                        f"shared helper"
                    ),
                    severity="warning",
                )
            )

    @staticmethod
    def _check_broad_except(tree: Module, report: ValidationReport) -> None:
        """Flag overbroad except Exception / except BaseException (warning)."""
        for node in walk(tree):
            if not isinstance(node, ExceptHandler):
                continue
            if isinstance(node.type, Name) and node.type.id in {
                "Exception",
                "BaseException",
            }:
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=node.lineno,
                        rule="broad_except",
                        message=(
                            f"'except {node.type.id}' is overbroad; catch a "
                            f"specific type (ok only when logging and re-raising)"
                        ),
                        severity="warning",
                    )
                )

    @staticmethod
    def _check_assert(
        tree: Module,
        file_path: Path,
        report: ValidationReport,
    ) -> None:
        """Flag assert outside test files — python -O strips it."""
        name: str = file_path.name
        if (
            name.startswith("test_")
            or name.endswith("_test.py")
            or "tests" in file_path.parts
        ):
            return
        for node in walk(tree):
            if isinstance(node, Assert):
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=node.lineno,
                        rule="assert",
                        message=(
                            "assert is stripped by -O; raise ValueError/TypeError"
                        ),
                        severity="warning",
                    )
                )

    @staticmethod
    def _collect_raises(node: AST, out: list[Raise]) -> None:
        """Collect Raise nodes in node, not descending into nested def/class."""
        if isinstance(node, Raise):
            out.append(node)
        child: AST
        for child in iter_child_nodes(node):
            if isinstance(child, (FunctionDef, AsyncFunctionDef, ClassDef)):
                continue
            ValidationRules._collect_raises(child, out)

    @staticmethod
    def _check_raise_from(tree: Module, report: ValidationReport) -> None:
        """Flag 'raise X' inside except without 'from exc' (B904, warning)."""
        for handler in walk(tree):
            if not isinstance(handler, ExceptHandler):
                continue
            raises: list[Raise] = []
            stmt_node: stmt
            for stmt_node in handler.body:
                ValidationRules._collect_raises(stmt_node, raises)
            raised: Raise
            for raised in raises:
                if raised.exc is not None and raised.cause is None:
                    report.issues.append(
                        ValidationIssue(
                            file=report.file,
                            line=raised.lineno,
                            rule="raise_from",
                            message=(
                                "raise inside except without 'from exc'; "
                                "preserve the traceback chain"
                            ),
                            severity="warning",
                        )
                    )

    @staticmethod
    def _check_inline_imports(tree: Module, report: ValidationReport) -> None:
        """Flag imports inside functions/methods (should be at top level)."""
        for node in walk(tree):
            if not isinstance(node, (FunctionDef, AsyncFunctionDef)):
                continue
            for child in walk(node):
                if (
                    isinstance(child, (Import, ImportFrom))
                    and child.lineno > node.lineno
                ):
                    report.issues.append(
                        ValidationIssue(
                            file=report.file,
                            line=child.lineno,
                            rule="inline_import",
                            message=f"Import inside {node.name}() — move to top level",
                            severity="warning",
                        )
                    )

    @staticmethod
    def _check_print_usage(tree: Module, report: ValidationReport) -> None:
        """Flag print() usage in non-test code (prefer logging)."""
        for node in walk(tree):
            if not isinstance(node, Call):
                continue
            if isinstance(node.func, Name) and node.func.id == "print":
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=node.lineno,
                        rule="print_usage",
                        message="print() — prefer logging module",
                        severity="warning",
                    )
                )

    @staticmethod
    def _check_classvar(tree: Module, report: ValidationReport) -> None:
        """Flag class-level constants missing ClassVar annotation."""
        for node in walk(tree):
            if not isinstance(node, ClassDef):
                continue
            for item in node.body:
                if not isinstance(item, AnnAssign):
                    continue
                if not isinstance(item.target, Name):
                    continue
                name = item.target.id
                if name.startswith("_"):
                    continue
                if item.annotation is None:
                    continue
                # Check if it's a constant (UPPERCASE).
                if name.isupper():
                    ann_str = dump(item.annotation)
                    if "ClassVar" not in ann_str:
                        report.issues.append(
                            ValidationIssue(
                                file=report.file,
                                line=item.lineno,
                                rule="classvar",
                                message=f"Class constant {name} should use ClassVar",
                                severity="warning",
                            )
                        )
