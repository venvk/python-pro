#!/usr/bin/env python3
# cli/validator.py — Validate Python files against python-pro rules.

from __future__ import annotations

from ast import (
    AST,
    AnnAssign,
    Assign,
    AsyncFunctionDef,
    Attribute,
    Call,
    ClassDef,
    Constant,
    FunctionDef,
    If,
    Import,
    ImportFrom,
    Module,
    Name,
    Subscript,
    arguments,
    expr,
    get_docstring,
    parse,
    walk,
)
from pathlib import Path
from sys import argv, exit
from typing import ClassVar

__all__ = ["PythonProValidator", "ValidationIssue", "ValidationReport"]


from cli.constants import is_ignored
from cli.design_rules import DesignRules
from cli.typing_rules import TypingRules
from cli.validation_rules import ValidationIssue as ValidationIssue
from cli.validation_rules import ValidationReport as ValidationReport
from cli.validation_rules import ValidationRules


class PythonProValidator(ValidationRules):
    """Validate Python files against python-pro rules."""

    __slots__: tuple[str, ...] = ()

    BANNED_TYPES: ClassVar[frozenset[str]] = frozenset({"Any", "Optional"})
    SELF_MANAGED: ClassVar[tuple[str, ...]] = (
        "Enum",
        "Flag",
        "Base",
        "BaseModel",
        "BaseSettings",
        "Model",
        "Error",
        "Exception",
        "Warning",
    )

    @staticmethod
    def validate(file_path: Path, tree: Module | None = None) -> ValidationReport:
        """Validate a single file. Accepts optional pre-parsed AST tree."""
        report: ValidationReport = ValidationReport(file=str(file_path))

        try:
            content: str = file_path.read_text(encoding="utf-8")
            lines: list[str] = content.split("\n")
            if tree is None:
                tree = parse(content)
        except (SyntaxError, UnicodeDecodeError, OSError) as exc:
            report.issues.append(
                ValidationIssue(
                    file=str(file_path),
                    line=(exc.lineno or 0) if isinstance(exc, SyntaxError) else 0,
                    rule="read" if isinstance(exc, OSError) else "syntax",
                    message=str(exc),
                    severity="error",
                )
            )
            return report

        PythonProValidator._check_shebang(lines, report)
        PythonProValidator._check_path_comment(lines, report)
        PythonProValidator._check_docstrings(tree, report)
        PythonProValidator._check_slots(tree, report)
        PythonProValidator._check_annotations(tree, report)
        TypingRules.check(tree, report)
        DesignRules.check(tree, report)
        PythonProValidator._check_imports(tree, report)
        PythonProValidator._check_match_case(tree, report)
        PythonProValidator._check_banned_types(tree, report)
        PythonProValidator._check_comparisons(tree, report)
        PythonProValidator._check_mutable_defaults(tree, report)
        PythonProValidator._check_bare_except(tree, report)
        PythonProValidator._check_wildcard_imports(tree, report)
        PythonProValidator._check_function_length(tree, report)
        PythonProValidator._check_duplicate_functions(tree, report)
        PythonProValidator._check_broad_except(tree, report)
        PythonProValidator._check_assert(tree, file_path, report)
        PythonProValidator._check_raise_from(tree, report)
        PythonProValidator._check_inline_imports(tree, report)
        PythonProValidator._check_print_usage(tree, report)
        PythonProValidator._check_classvar(tree, report)

        return report

    @staticmethod
    def _check_shebang(lines: list[str], report: ValidationReport) -> None:
        """Check for shebang line."""
        if not lines or not lines[0].startswith("#!"):
            report.issues.append(
                ValidationIssue(
                    file=report.file,
                    line=1,
                    rule="shebang",
                    message="Missing shebang line",
                    severity="error",
                )
            )

    @staticmethod
    def _check_path_comment(lines: list[str], report: ValidationReport) -> None:
        """Check for path comment."""
        if len(lines) > 1 and not lines[1].startswith("#"):
            report.issues.append(
                ValidationIssue(
                    file=report.file,
                    line=2,
                    rule="path_comment",
                    message="Missing path comment",
                    severity="warning",
                )
            )

    @staticmethod
    def _check_docstrings(tree: Module, report: ValidationReport) -> None:
        """Flag missing one-line docstrings on PUBLIC classes/functions only."""
        for node in walk(tree):
            if not isinstance(
                node,
                (ClassDef, FunctionDef, AsyncFunctionDef),
            ):
                continue
            if node.name.startswith("_") or get_docstring(node):
                continue
            is_class: bool = isinstance(node, ClassDef)
            kind: str = "class" if is_class else "function"
            label: str = node.name if is_class else f"{node.name}()"
            report.issues.append(
                ValidationIssue(
                    file=report.file,
                    line=node.lineno,
                    rule="docstring",
                    message=f"Public {kind} {label} missing docstring",
                    severity="warning",
                )
            )

    @staticmethod
    def _decorator_name(node: expr) -> str:
        """Decorator's bound name: handles @dec, @dec(...), and @mod.dec."""
        if isinstance(node, Name):
            return node.id
        if isinstance(node, Call):
            return PythonProValidator._decorator_name(node.func)
        if isinstance(node, Attribute):
            return node.attr
        return ""

    @staticmethod
    def _check_slots(tree: Module, report: ValidationReport) -> None:
        """Check for __slots__ on classes."""
        for node in walk(tree):
            if isinstance(node, ClassDef):
                if not PythonProValidator._needs_slots(node):
                    continue

                has_slots: bool = False
                for n in node.body:
                    if isinstance(n, Assign) and any(
                        isinstance(t, Name) and t.id == "__slots__" for t in n.targets
                    ):
                        has_slots = True
                        break
                    if (
                        isinstance(n, AnnAssign)
                        and isinstance(n.target, Name)
                        and n.target.id == "__slots__"
                    ):
                        has_slots = True
                        break

                if not has_slots:
                    report.issues.append(
                        ValidationIssue(
                            file=report.file,
                            line=node.lineno,
                            rule="slots",
                            message=PythonProValidator._slots_message(node),
                        )
                    )

    @staticmethod
    def _base_names(node: ClassDef) -> set[str]:
        """Names of the base classes, without modules or type arguments."""
        names: set[str] = set()
        for base in node.bases:
            target: expr = base.value if isinstance(base, Subscript) else base
            match target:
                case Name(id=name) | Attribute(attr=name):
                    names.add(name)
                case _:
                    pass
        return names

    @staticmethod
    def _needs_slots(node: ClassDef) -> bool:
        """Tell whether a class controls its own attribute storage."""
        for decorator in node.decorator_list:
            if PythonProValidator._decorator_name(decorator) == "dataclass":
                return not (
                    isinstance(decorator, Call)
                    and any(
                        keyword.arg == "slots"
                        and isinstance(keyword.value, Constant)
                        and keyword.value.value is True
                        for keyword in decorator.keywords
                    )
                )
        # Enums, typed dicts and ORM or Pydantic models manage storage themselves.
        # Tests and exceptions gain nothing from slots.
        return not any(
            name in {"TypedDict", "NamedTuple", "Protocol", "TestCase", "Struct"}
            or name.endswith(PythonProValidator.SELF_MANAGED)
            for name in PythonProValidator._base_names(node)
        )

    @staticmethod
    def _slots_message(node: ClassDef) -> str:
        if node.decorator_list and any(
            PythonProValidator._decorator_name(d) == "dataclass"
            for d in node.decorator_list
        ):
            return f"Dataclass {node.name} should use @dataclass(slots=True)"
        return f"Class {node.name} missing __slots__"

    @staticmethod
    def _check_annotations(tree: Module, report: ValidationReport) -> None:
        """Flag class attributes assigned without an annotation."""
        for node in walk(tree):
            # Enum members must stay unannotated to remain members.
            if isinstance(node, ClassDef) and not any(
                name.endswith(("Enum", "Flag"))
                for name in PythonProValidator._base_names(node)
            ):
                PythonProValidator._check_class_attrs(node, report)

    @staticmethod
    def _check_class_attrs(
        node: ClassDef,
        report: ValidationReport,
    ) -> None:
        """Flag class attributes assigned without a type annotation."""
        for item in node.body:
            if not isinstance(item, Assign):
                continue
            for target in item.targets:
                if not isinstance(target, Name):
                    continue
                name: str = target.id
                if name == "__slots__" or (
                    name.startswith("__") and name.endswith("__")
                ):
                    continue
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=item.lineno,
                        rule="annotation",
                        message=f"Class attribute '{name}' missing annotation",
                    )
                )

    @staticmethod
    def _check_imports(tree: Module, report: ValidationReport) -> None:
        """Check for import style."""
        for node in walk(tree):
            if isinstance(node, Import):
                for alias in node.names:
                    # "import numpy as np" is an established, unambiguous form.
                    if alias.asname is None:
                        report.issues.append(
                            ValidationIssue(
                                file=report.file,
                                line=node.lineno,
                                rule="import",
                                message=(
                                    f"Use 'from {alias.name} import ...' "
                                    f"not 'import {alias.name}'"
                                ),
                            )
                        )

    @staticmethod
    def _check_match_case(tree: Module, report: ValidationReport) -> None:
        """Flag value-dispatch if/elif chains of 3+ branches (use match/case)."""
        elif_continuations: set[int] = set()
        for node in walk(tree):
            if (
                isinstance(node, If)
                and len(node.orelse) == 1
                and isinstance(node.orelse[0], If)
            ):
                elif_continuations.add(id(node.orelse[0]))
        for node in walk(tree):
            if not isinstance(node, If) or id(node) in elif_continuations:
                continue
            branches: int = 1
            cursor: If = node
            while len(cursor.orelse) == 1 and isinstance(cursor.orelse[0], If):
                branches += 1
                cursor = cursor.orelse[0]
            if branches >= 3:
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=node.lineno,
                        rule="match_case",
                        message=(
                            f"if/elif chain of {branches} branches; use match/case"
                        ),
                        severity="warning",
                    )
                )

    @staticmethod
    def _check_banned_types(tree: Module, report: ValidationReport) -> None:
        """Flag Any / Optional in annotations and typing imports."""
        for node in walk(tree):
            if isinstance(node, ImportFrom) and node.module == "typing":
                for alias in node.names:
                    if alias.name in PythonProValidator.BANNED_TYPES:
                        report.issues.append(
                            ValidationIssue(
                                file=report.file,
                                line=node.lineno,
                                rule="banned_type",
                                message=(
                                    f"Banned import typing.{alias.name}; use a precise "
                                    f"type, 'object', or 'X | None'"
                                ),
                                severity="error",
                            )
                        )
            for ann in PythonProValidator._annotations_of(node):
                if PythonProValidator._names_in(ann) & PythonProValidator.BANNED_TYPES:
                    report.issues.append(
                        ValidationIssue(
                            file=report.file,
                            line=ann.lineno,
                            rule="banned_type",
                            message=(
                                "Any/Optional banned; use a precise type or 'X | None'"
                            ),
                            severity="error",
                        )
                    )

    @staticmethod
    def _annotations_of(node: AST) -> list[expr]:
        """Collect annotation expressions attached to a node."""
        anns: list[expr] = []
        if isinstance(node, (FunctionDef, AsyncFunctionDef)):
            if node.returns is not None:
                anns.append(node.returns)
            args: arguments = node.args
            for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs):
                if arg.annotation is not None:
                    anns.append(arg.annotation)
            for extra in (args.vararg, args.kwarg):
                if extra is not None and extra.annotation is not None:
                    anns.append(extra.annotation)
        elif isinstance(node, AnnAssign) and node.annotation is not None:
            anns.append(node.annotation)
        return anns

    @staticmethod
    def _names_in(node: expr) -> set[str]:
        """Return every Name id and Attribute attr used inside an expression."""
        found: set[str] = set()
        sub: AST
        for sub in walk(node):
            if isinstance(sub, Name):
                found.add(sub.id)
            elif isinstance(sub, Attribute):
                found.add(sub.attr)
        return found


def validate_directory(dir_path: Path) -> list[ValidationReport]:
    """Validate one Python file, or every Python file in a directory."""
    reports: list[ValidationReport] = []
    found = [dir_path] if dir_path.is_file() else sorted(dir_path.rglob("*.py"))
    for f in found:
        if is_ignored(f, dir_path):
            continue
        report: ValidationReport = PythonProValidator.validate(f)
        if report.issues:
            reports.append(report)
    return reports


def print_reports(reports: list[ValidationReport]) -> None:
    """Print validation reports."""
    total_errors: int = 0
    total_warnings: int = 0

    for report in reports:
        if report.issues:
            print(f"\n{'=' * 60}")
            print(f"File: {report.file}")
            print(f"{'=' * 60}")
            for issue in report.issues:
                icon: str = "❌" if issue.severity == "error" else "⚠️"
                print(f"  {icon} Line {issue.line}: [{issue.rule}] {issue.message}")
            total_errors += report.error_count
            total_warnings += report.warning_count

    print(f"\n{'=' * 60}")
    print(f"Summary: {total_errors} errors, {total_warnings} warnings")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    if len(argv) < 2:
        print("Usage: python -m cli.validator <directory>")
        exit(1)

    dir_path: Path = Path(argv[1])
    if not dir_path.exists():
        print(f"Directory not found: {dir_path}")
        exit(1)

    reports: list[ValidationReport] = validate_directory(dir_path)
    print_reports(reports)
