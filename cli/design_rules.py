#!/usr/bin/env python3
# cli/design_rules.py — Check the design and concurrency limits a parser can measure.
from __future__ import annotations

from ast import (
    AST,
    AsyncFunctionDef,
    Attribute,
    Await,
    Call,
    ClassDef,
    FunctionDef,
    Import,
    ImportFrom,
    Lambda,
    Module,
    Name,
    iter_child_nodes,
    walk,
)
from collections.abc import Iterator
from typing import ClassVar

from cli.validation_rules import ValidationIssue, ValidationReport

__all__ = ["DesignRules"]


class DesignRules:
    """Flag classes and functions that do too much, and blocked event loops."""

    __slots__: tuple[str, ...] = ()

    MAX_PUBLIC_METHODS: ClassVar[int] = 20
    MAX_PARAMETERS: ClassVar[int] = 7
    BLOCKING: ClassVar[frozenset[str]] = frozenset(
        {
            "time.sleep",
            "requests.get",
            "requests.post",
            "requests.put",
            "requests.delete",
            "requests.request",
            "subprocess.run",
            "subprocess.check_output",
            "subprocess.check_call",
            "urllib.request.urlopen",
            "httpx.get",
            "httpx.post",
            "httpx.request",
            "socket.create_connection",
        }
    )

    @classmethod
    def check(cls, tree: Module, report: ValidationReport) -> None:
        """Run every design check on a module."""
        origins: dict[str, str] = cls._origins(tree)
        for node in walk(tree):
            match node:
                case ClassDef():
                    cls._check_class(node, report)
                case FunctionDef():
                    cls._check_parameters(node, report)
                case AsyncFunctionDef():
                    cls._check_parameters(node, report)
                    cls._check_blocking(node, origins, report)
                case _:
                    pass

    @classmethod
    def _check_class(cls, node: ClassDef, report: ValidationReport) -> None:
        public: int = sum(
            isinstance(item, (FunctionDef, AsyncFunctionDef))
            # A visitor needs one method per node type, a test class one per case.
            and not item.name.startswith(("_", "visit_", "test_"))
            for item in node.body
        )
        if public > cls.MAX_PUBLIC_METHODS:
            report.issues.append(
                ValidationIssue(
                    file=report.file,
                    line=node.lineno,
                    rule="large_class",
                    message=(
                        f"Class {node.name} has {public} public methods "
                        f"(max {cls.MAX_PUBLIC_METHODS}); split it by responsibility"
                    ),
                    severity="warning",
                )
            )

    @classmethod
    def _check_parameters(
        cls, node: FunctionDef | AsyncFunctionDef, report: ValidationReport
    ) -> None:
        names: list[str] = [
            param.arg
            for param in (
                *node.args.posonlyargs,
                *node.args.args,
                *node.args.kwonlyargs,
            )
            if param.arg not in {"self", "cls"}
        ]
        # A constructor may list the collaborators it receives.
        if len(names) > cls.MAX_PARAMETERS and node.name != "__init__":
            report.issues.append(
                ValidationIssue(
                    file=report.file,
                    line=node.lineno,
                    rule="many_parameters",
                    message=(
                        f"{node.name}() takes {len(names)} parameters "
                        f"(max {cls.MAX_PARAMETERS}); group related ones in a dataclass"
                    ),
                    severity="warning",
                )
            )

    @classmethod
    def _check_blocking(
        cls,
        node: AsyncFunctionDef,
        origins: dict[str, str],
        report: ValidationReport,
    ) -> None:
        for call in cls._direct_calls(node):
            name: str = cls._resolve(call.func, origins)
            if name in cls.BLOCKING:
                report.issues.append(
                    ValidationIssue(
                        file=report.file,
                        line=call.lineno,
                        rule="blocking_call",
                        message=(
                            f"{name}() blocks the event loop in {node.name}(); "
                            "use an async equivalent or asyncio.to_thread()"
                        ),
                    )
                )

    @classmethod
    def _direct_calls(cls, node: AST) -> Iterator[Call]:
        """Yield calls that run in this coroutine, not in nested functions."""
        for child in iter_child_nodes(node):
            if isinstance(child, (FunctionDef, AsyncFunctionDef, Lambda, ClassDef)):
                continue
            if isinstance(child, Await) and isinstance(child.value, Call):
                yield from cls._direct_calls(child.value)
                continue
            if isinstance(child, Call):
                yield child
            yield from cls._direct_calls(child)

    @classmethod
    def _resolve(cls, target: AST, origins: dict[str, str]) -> str:
        match target:
            case Name(id=name):
                return origins.get(name, name)
            case Attribute(value=value, attr=attr):
                return f"{cls._resolve(value, origins)}.{attr}"
            case _:
                return ""

    @staticmethod
    def _origins(tree: Module) -> dict[str, str]:
        """Map names to the dotted path they were imported from."""
        origins: dict[str, str] = {}
        for node in walk(tree):
            match node:
                case ImportFrom(module=str() as module, names=names):
                    for alias in names:
                        origins[alias.asname or alias.name] = f"{module}.{alias.name}"
                case Import(names=names):
                    for alias in names:
                        if alias.asname:
                            origins[alias.asname] = alias.name
                case _:
                    pass
        return origins
