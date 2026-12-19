#!/usr/bin/env python3
# cli/refactor_suggestions.py
from __future__ import annotations

from ast import (
    Add,
    AnnAssign,
    Assign,
    AsyncFunctionDef,
    Attribute,
    AugAssign,
    Call,
    ClassDef,
    Constant,
    Dict,
    For,
    FunctionDef,
    If,
    JoinedStr,
    List,
    Module,
    Name,
    Pass,
    Set,
    Try,
    Tuple,
    While,
    expr,
    walk,
)
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class RefactorSuggestion:
    """An auto-detected refactoring opportunity."""

    file: str
    line: int
    pattern: str
    description: str
    before: str
    after: str
    confidence: float  # 0.0 to 1.0

    def to_compact(self) -> str:
        return f"[{self.pattern}] L{self.line}: {self.description}"


def _is_dataclass_decorator(decorator: expr) -> bool:
    """True if a decorator is `dataclass` or `dataclass(...)`."""
    target = decorator.func if isinstance(decorator, Call) else decorator
    if isinstance(target, Name):
        return target.id == "dataclass"
    if isinstance(target, Attribute):
        return target.attr == "dataclass"
    return False


def scan_tree(
    file_path: str,
    tree: Module,
) -> list[RefactorSuggestion]:
    """Scan AST for common refactoring patterns."""
    suggestions: list[RefactorSuggestion] = []
    source_lines: list[str]
    try:
        source_lines = (
            Path(file_path)
            .read_text(
                encoding="utf-8",
                errors="replace",
            )
            .splitlines()
        )
    except OSError:
        return suggestions

    for node in walk(tree):
        # Pattern 1: if/elif/elif chain to match/case
        if isinstance(node, If):
            chain_len = _count_elif_chain(node)
            if chain_len >= 3:
                src = (
                    source_lines[node.lineno - 1]
                    if node.lineno <= len(source_lines)
                    else ""
                )
                suggestions.append(
                    RefactorSuggestion(
                        file=file_path,
                        line=node.lineno,
                        pattern="if_to_match",
                        description=f"if/elif ({chain_len} branches) to match/case",
                        before=src.strip(),
                        after="match value:\n    case ...: ...",
                        confidence=0.8,
                    )
                )

        # Pattern 2: isinstance(x, (A, B)) to match/case
        if (
            isinstance(node, Call)
            and isinstance(node.func, Name)
            and node.func.id == "isinstance"
            and len(node.args) > 1
        ):
            second = node.args[1]
            if isinstance(second, Tuple) and len(second.elts) > 3:
                src = (
                    source_lines[node.lineno - 1]
                    if node.lineno <= len(source_lines)
                    else ""
                )
                suggestions.append(
                    RefactorSuggestion(
                        file=file_path,
                        line=node.lineno,
                        pattern="isinstance_to_match",
                        description=f"isinstance ({len(second.elts)}) to match/case",
                        before=src.strip(),
                        after="match value:\n    case TypeA: ...\n    case TypeB: ...",
                        confidence=0.7,
                    )
                )

        # Pattern 3: mutable default argument
        if isinstance(node, (FunctionDef, AsyncFunctionDef)):
            for default in node.args.defaults + node.args.kw_defaults:
                if default and isinstance(default, (List, Dict, Set)):
                    src = (
                        source_lines[node.lineno - 1]
                        if node.lineno <= len(source_lines)
                        else ""
                    )
                    suggestions.append(
                        RefactorSuggestion(
                            file=file_path,
                            line=node.lineno,
                            pattern="mutable_default",
                            description=f"Mutable default in {node.name}(): use None",
                            before=src.strip(),
                            after=(
                                f"def {node.name}(..., items=None):\n"
                                "    if items is None:\n        items = []"
                            ),
                            confidence=0.95,
                        )
                    )

        # Pattern 4: try/except/pass to contextlib.suppress
        if isinstance(node, Try):
            for handler in node.handlers:
                if (
                    (
                        handler.type is None
                        or (
                            isinstance(handler.type, Name)
                            and handler.type.id == "Exception"
                        )
                    )
                    and len(handler.body) == 1
                    and isinstance(handler.body[0], Pass)
                ):
                    src = (
                        source_lines[node.lineno - 1]
                        if node.lineno <= len(source_lines)
                        else ""
                    )
                    exc_name = ""
                    if handler.type and isinstance(handler.type, Name):
                        exc_name = handler.type.id
                    suggestions.append(
                        RefactorSuggestion(
                            file=file_path,
                            line=node.lineno,
                            pattern="suppress",
                            description=f"except {exc_name}/pass to suppress()",
                            before=src.strip(),
                            after=f"with suppress({exc_name}): ...",
                            confidence=0.85,
                        )
                    )

        # Pattern 5: string concat in loop to join
        if isinstance(node, (For, While)):
            for child in walk(node):
                if (
                    isinstance(child, AugAssign)
                    and isinstance(child.op, Add)
                    and isinstance(child.value, (Constant, JoinedStr))
                ):
                    src = (
                        source_lines[child.lineno - 1]
                        if child.lineno <= len(source_lines)
                        else ""
                    )
                    suggestions.append(
                        RefactorSuggestion(
                            file=file_path,
                            line=child.lineno,
                            pattern="join_in_loop",
                            description="String concat in loop: use ''.join()",
                            before=src.strip(),
                            after="parts = []; result = ''.join(parts)",
                            confidence=0.9,
                        )
                    )
                    break

        # Pattern 6: class without __slots__
        if isinstance(node, ClassDef):
            # A @dataclass(slots=True) generates __slots__ itself; never flag it.
            is_dataclass = any(_is_dataclass_decorator(d) for d in node.decorator_list)
            has_slots = False
            for item in node.body:
                if isinstance(item, Assign):
                    for target in item.targets:
                        if isinstance(target, Name) and target.id == "__slots__":
                            has_slots = True
                elif (
                    isinstance(item, AnnAssign)
                    and isinstance(item.target, Name)
                    and item.target.id == "__slots__"
                ):
                    has_slots = True
            if not has_slots and not is_dataclass:
                # Skip small classes.
                methods = [
                    m
                    for m in node.body
                    if isinstance(m, (FunctionDef, AsyncFunctionDef))
                ]
                if len(methods) > 2:
                    suggestions.append(
                        RefactorSuggestion(
                            file=file_path,
                            line=node.lineno,
                            pattern="add_slots",
                            description=(
                                f"Class {node.name} missing __slots__ "
                                f"({len(methods)} methods)"
                            ),
                            before=f"class {node.name}:",
                            after=(
                                f"class {node.name}:\n"
                                "    __slots__ = ('field1', 'field2')"
                            ),
                            confidence=0.6,
                        )
                    )

    return suggestions


def _count_elif_chain(node: If) -> int:
    """Count the length of an if/elif chain."""
    count = 1
    current = node
    while current.orelse:
        if len(current.orelse) == 1 and isinstance(current.orelse[0], If):
            count += 1
            current = current.orelse[0]
        else:
            break
    return count
