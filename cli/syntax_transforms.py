#!/usr/bin/env python3
# cli/syntax_transforms.py
from __future__ import annotations

from ast import Compare, Constant, Eq, If, Is, Name, dump, parse, walk
from collections.abc import Callable
from functools import partial
from io import StringIO
from re import compile as re_compile
from re import search
from tokenize import COMMENT, STRING, TokenError, generate_tokens


class SyntaxTransforms:
    """Rewrite branching and type annotations in Python source."""

    __slots__ = ()

    @staticmethod
    def convert_ifelif_to_matchcase(
        source: str, filename: str = ""
    ) -> tuple[str, list[str]]:
        """Convert if/elif chains (3+) comparing same variable to match/case."""
        try:
            tree = parse(source)
        except SyntaxError:
            return source, []

        lines = source.splitlines(keepends=True)
        changes: list[str] = []
        replacements: list[tuple[int, int, str]] = []  # (start, end, replacement)

        for node in walk(tree):
            if not isinstance(node, If):
                continue

            # Collect the chain: if -> elif -> elif -> ...
            chain: list[If] = []
            current: If | None = node
            while current and isinstance(current, If):
                chain.append(current)
                if len(current.orelse) == 1 and isinstance(current.orelse[0], If):
                    current = current.orelse[0]
                else:
                    break

            if len(chain) < 3:
                continue

            # Check if all compare the same variable.
            var_name: str | None = None
            valid = True
            for item in chain:
                if not isinstance(item.test, Compare):
                    valid = False
                    break
                if (
                    len(item.test.ops) == 1
                    and isinstance(item.test.ops[0], (Eq, Is))
                    and len(item.test.comparators) == 1
                ):
                    comparator = item.test.comparators[0]
                    left = item.test.left
                    if isinstance(left, Name) and isinstance(comparator, Constant):
                        if var_name is None:
                            var_name = left.id
                        elif var_name != left.id:
                            valid = False
                            break
                    else:
                        valid = False
                        break
                else:
                    valid = False
                    break

            if not valid or var_name is None:
                continue

            # Find the end of the chain (last elif's body end).
            last = chain[-1]
            end_line = last.end_lineno or last.lineno

            # Check if there's an else block.
            has_else = len(last.orelse) > 0 and not (
                len(last.orelse) == 1 and isinstance(last.orelse[0], If)
            )

            # Build match/case.
            indent = " " * (node.col_offset)
            body_indent = indent + "    "
            case_indent = body_indent + "    "

            parts: list[str] = [f"{indent}match {var_name}:\n"]
            for item in chain:
                if not isinstance(item.test, Compare):
                    return source, []
                value = item.test.comparators[0]
                if isinstance(value, Constant):
                    pattern = repr(value.value)
                else:
                    pattern = dump(value)

                # Get body lines.
                body_lines: list[str] = []
                for stmt in item.body:
                    start = stmt.lineno - 1
                    end = stmt.end_lineno or stmt.lineno
                    for i in range(start, end):
                        body_lines.append(f"{case_indent}{lines[i].lstrip()}")

                parts.append(f"{body_indent}case {pattern}:\n")
                parts.extend(body_line + "\n" for body_line in body_lines)

            # Handle else.
            if has_else:
                else_stmts = last.orelse
                # Filter out If nodes that are part of the chain.
                actual_else = [s for s in else_stmts if not isinstance(s, If)]
                if actual_else:
                    parts.append(f"{body_indent}case _:\n")
                    for stmt in actual_else:
                        start = stmt.lineno - 1
                        end = stmt.end_lineno or stmt.lineno
                        for i in range(start, end):
                            parts.append(f"{case_indent}{lines[i].lstrip()}\n")

            replacement = "".join(parts)
            replacements.append((node.lineno - 1, end_line, replacement))
            changes.append(
                f"converted if/elif chain to match/case (line {node.lineno})"
            )

        # Apply replacements in reverse order.
        for start, end, replacement in reversed(replacements):
            lines[start:end] = [replacement]

        if changes:
            return "".join(lines), changes
        return source, []

    @staticmethod
    def _apply_to_code_only(
        source: str,
        transform: Callable[[str], str],
    ) -> str:
        """Run a text transform on code only, leaving strings and comments intact.

        The type-modernization regexes match bare names like ``List[...]``. Applied
        to raw source they would also rewrite matches inside docstrings, string
        literals, and comments (e.g. code-generation templates). This masks every
        STRING and COMMENT token with a bracket-free sentinel, runs ``transform`` on
        the masked text (so the regexes still see across ``Name[...]`` tokens), then
        restores the original spans verbatim.
        """
        try:
            tokens = list(generate_tokens(StringIO(source).readline))
        except (TokenError, IndentationError, SyntaxError):
            # Unparseable source: never risk corrupting it — transform nothing.
            return source

        lines: list[str] = source.splitlines(keepends=True)

        def _row(r: int) -> str:
            return lines[r - 1] if 0 <= r - 1 < len(lines) else ""

        def _slice(start: tuple[int, int], end: tuple[int, int]) -> str:
            (sr, sc), (er, ec) = start, end
            if sr == er:
                return _row(sr)[sc:ec]
            piece: list[str] = [_row(sr)[sc:]]
            piece.extend(_row(r) for r in range(sr + 1, er))
            piece.append(_row(er)[:ec])
            return "".join(piece)

        protected: dict[str, str] = {}
        masked: list[str] = []
        last_end: tuple[int, int] = (1, 0)
        for tok in tokens:
            masked.append(_slice(last_end, tok.start))
            if tok.type in (STRING, COMMENT):
                key: str = f"\x00{len(protected)}\x00"
                protected[key] = tok.string
                masked.append(key)
            else:
                masked.append(tok.string)
            last_end = tok.end

        transformed: str = transform("".join(masked))
        for key, original in protected.items():
            transformed = transformed.replace(key, original)
        return transformed

    @staticmethod
    def modernize_type_annotations(
        source: str, filename: str = ""
    ) -> tuple[str, list[str]]:
        """Modernize type annotations: X | None, list[X], dict[X, Y], etc."""
        # Mapping of old-style to new-style annotations.
        TYPE_MAP: dict[str, str] = {
            "List": "list",
            "Dict": "dict",
            "Tuple": "tuple",
            "Set": "set",
            "FrozenSet": "frozenset",
            "Type": "type",
        }

        changes: list[str] = []
        result = source

        # Handle Optional[X] to X | None (code tokens only, never inside strings).
        optional_pattern = re_compile(r"Optional\[([^\[\]]+)\]")
        if optional_pattern.search(result):
            result = SyntaxTransforms._apply_to_code_only(
                result, lambda s: optional_pattern.sub(r"\1 | None", s)
            )
            changes.append("modernized Optional[X] to X | None")

        # Handle Union[X, Y] to X | Y.
        union_pattern = re_compile(r"Union\[([^\[\]]+)\]")
        if union_pattern.search(result):
            result = SyntaxTransforms._apply_to_code_only(
                result, lambda s: union_pattern.sub(r"\1", s)
            )
            changes.append("modernized Union[X, Y] to X | Y")

        # Handle old-style generic types.
        for old, new in TYPE_MAP.items():
            pattern = re_compile(rf"\b{old}\[([^\[\]]+(?:\[[^\[\]]*\])?)\]")
            if pattern.search(result):
                result = SyntaxTransforms._apply_to_code_only(
                    result, partial(pattern.sub, rf"{new}[\1]")
                )
                changes.append(f"modernized {old}[X] to {new}[X]")

        # Remove unused typing imports if we modernized.
        if changes:
            # Check if we can remove typing imports.
            typing_imports = [
                "Optional",
                "Union",
                "List",
                "Dict",
                "Tuple",
                "Set",
                "FrozenSet",
                "Type",
            ]
            for imp in typing_imports:
                # Check if the type is still used.
                if search(rf"\b{imp}\[", result):
                    continue
                # Remove from typing import.
                import_pattern = re_compile(
                    rf"from typing import ([^\n]*\b{imp}\b[^\n]*)\n"
                )
                match = import_pattern.search(result)
                if match:
                    imports = match.group(1)
                    new_imports = [
                        i.strip() for i in imports.split(",") if i.strip() != imp
                    ]
                    if new_imports:
                        result = (
                            result[: match.start()]
                            + f"from typing import {', '.join(new_imports)}\n"
                            + result[match.end() :]
                        )
                    else:
                        result = result[: match.start()] + result[match.end() :]

        if changes:
            return result, changes
        return source, []
