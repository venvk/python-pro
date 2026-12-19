#!/usr/bin/env python3
# cli/typing_rules.py — Check how completely and how clearly code is typed.
from __future__ import annotations

from ast import (
    AST,
    AnnAssign,
    Assign,
    AsyncFunctionDef,
    Attribute,
    BinOp,
    Call,
    ClassDef,
    Constant,
    Dict,
    FunctionDef,
    List,
    Module,
    Name,
    Subscript,
    Tuple,
    arg,
    expr,
    iter_child_nodes,
    parse,
    walk,
)
from collections.abc import Iterator
from typing import ClassVar

from cli.validation_rules import ValidationIssue, ValidationReport

__all__ = ["TypingRules"]


class TypingRules:
    """Require annotations that are present, specific and shallow."""

    __slots__: tuple[str, ...] = ()

    MAX_TYPE_DEPTH: ClassVar[int] = 3
    GENERICS: ClassVar[frozenset[str]] = frozenset(
        {
            "list",
            "dict",
            "set",
            "frozenset",
            "tuple",
            "type",
            "deque",
            "defaultdict",
            "Counter",
            "OrderedDict",
            "Callable",
            "Iterable",
            "Iterator",
            "Sequence",
            "Mapping",
            "MutableMapping",
            "Generator",
            "AsyncIterator",
            "AsyncIterable",
            "AsyncGenerator",
            "Awaitable",
            "Coroutine",
        }
    )
    # These wrap a type without adding structure the reader has to unpack.
    WRAPPERS: ClassVar[frozenset[str]] = frozenset(
        {"ClassVar", "Final", "Annotated", "Required", "NotRequired", "ReadOnly"}
    )

    @classmethod
    def check(cls, tree: Module, report: ValidationReport) -> None:
        """Run every typing check on a module."""
        for node in walk(tree):
            if isinstance(node, (FunctionDef, AsyncFunctionDef)):
                cls._check_signature(node, report)
        cls._check_empty_values(tree, report)
        for annotation in cls._annotations(tree):
            cls._check_annotation(annotation, report)

    @staticmethod
    def _add(report: ValidationReport, line: int, rule: str, message: str) -> None:
        report.issues.append(
            ValidationIssue(file=report.file, line=line, rule=rule, message=message)
        )

    @classmethod
    def _check_signature(
        cls, node: FunctionDef | AsyncFunctionDef, report: ValidationReport
    ) -> None:
        """Require a type on every parameter and on the return value."""
        if node.returns is None:
            cls._add(
                report,
                node.lineno,
                "annotation",
                f"Function {node.name}() missing return type",
            )
        missing: list[str] = [
            param.arg
            for param in cls._parameters(node)
            if param.annotation is None and param.arg not in {"self", "cls"}
        ]
        if missing:
            cls._add(
                report,
                node.lineno,
                "annotation",
                f"Function {node.name}() missing parameter types: {', '.join(missing)}",
            )

    @staticmethod
    def _parameters(node: FunctionDef | AsyncFunctionDef) -> list[arg]:
        params: list[arg] = [
            *node.args.posonlyargs,
            *node.args.args,
            *node.args.kwonlyargs,
        ]
        return params + [p for p in (node.args.vararg, node.args.kwarg) if p]

    @classmethod
    def _check_empty_values(cls, tree: Module, report: ValidationReport) -> None:
        """Require a type where an empty or None value gives no hint of one."""
        for scope in walk(tree):
            if not isinstance(scope, (FunctionDef, AsyncFunctionDef)):
                continue
            declared: set[str] = {param.arg for param in cls._parameters(scope)}
            for node in sorted(
                (
                    n
                    for n in cls._own_nodes(scope)
                    if isinstance(n, (Assign, AnnAssign))
                ),
                key=lambda n: n.lineno,
            ):
                if isinstance(node, AnnAssign):
                    declared.add(cls._target_name(node.target))
                    continue
                for target in node.targets:
                    name: str = cls._target_name(target)
                    if not name or name in declared:
                        continue
                    declared.add(name)
                    if scope.name != "__init__" and name.startswith("self."):
                        continue
                    if cls._is_empty(node.value):
                        cls._add(
                            report,
                            node.lineno,
                            "annotation",
                            f"Annotate '{name}': an empty value does not show its type",
                        )

    @classmethod
    def _own_nodes(cls, scope: AST) -> Iterator[AST]:
        """Walk a function without entering functions or classes nested in it."""
        for child in iter_child_nodes(scope):
            yield child
            if not isinstance(child, (FunctionDef, AsyncFunctionDef, ClassDef)):
                yield from cls._own_nodes(child)

    @staticmethod
    def _target_name(target: expr) -> str:
        match target:
            case Name(id=name):
                return name
            case Attribute(value=Name(id="self"), attr=name):
                return f"self.{name}"
            case _:
                return ""

    @staticmethod
    def _is_empty(value: expr) -> bool:
        match value:
            case Constant(value=None) | List(elts=[]) | Dict(keys=[]):
                return True
            case Call(func=Name(id="list" | "dict" | "set"), args=[], keywords=[]):
                return True
            case _:
                return False

    @classmethod
    def _annotations(cls, tree: Module) -> Iterator[expr]:
        for node in walk(tree):
            match node:
                case FunctionDef() | AsyncFunctionDef():
                    if node.returns:
                        yield node.returns
                    for param in cls._parameters(node):
                        if param.annotation:
                            yield param.annotation
                case AnnAssign(annotation=annotation):
                    yield annotation
                case _:
                    pass

    @classmethod
    def _check_annotation(cls, annotation: expr, report: ValidationReport) -> None:
        """Reject generics without arguments and deeply nested types."""
        root: expr = cls._unquoted(annotation)
        line: int = annotation.lineno
        for name in cls._bare_generics(root):
            cls._add(
                report,
                line,
                "bare_generic",
                f"Parametrize '{name}', for example {name}[...]",
            )
        depth: int = cls._depth(root)
        if depth > cls.MAX_TYPE_DEPTH:
            cls._add(
                report,
                line,
                "type_nesting",
                f"Type nested {depth} levels deep (max {cls.MAX_TYPE_DEPTH}); "
                "name the inner part with a TypeAlias, dataclass or TypedDict",
            )

    @staticmethod
    def _unquoted(annotation: expr) -> expr:
        """Read a string annotation as the type it spells."""
        if isinstance(annotation, Constant) and isinstance(annotation.value, str):
            try:
                return parse(annotation.value, mode="eval").body
            except SyntaxError:
                return annotation
        return annotation

    @classmethod
    def _bare_generics(cls, node: AST) -> Iterator[str]:
        match node:
            case Subscript(value=Name(id="Literal")):
                return
            case Subscript(value=value, slice=inner):
                if not isinstance(value, (Name, Attribute)):
                    yield from cls._bare_generics(value)
                yield from cls._bare_generics(inner)
            case Name(id=name) if name in cls.GENERICS:
                yield name
            case _:
                for child in iter_child_nodes(node):
                    yield from cls._bare_generics(child)

    @classmethod
    def _depth(cls, node: AST) -> int:
        """Count nested brackets: dict[str, list[int]] is two levels deep."""
        match node:
            case Subscript(value=Name(id="Literal")):
                return 0
            case Subscript(value=value, slice=inner):
                name: str = value.id if isinstance(value, Name) else ""
                return cls._depth(inner) + (name not in cls.WRAPPERS)
            case BinOp(left=left, right=right):
                return max(cls._depth(left), cls._depth(right))
            case Tuple(elts=elts) | List(elts=elts):
                return max((cls._depth(item) for item in elts), default=0)
            case _:
                return 0
