#!/usr/bin/env python3
# cli/control_flow.py
from __future__ import annotations

import ast


class ControlFlowTransforms:
    """Transform conditional branches and exception handlers."""

    __slots__ = ()

    @staticmethod
    def replace_isinstance_chain(
        source: str, filename: str = ""
    ) -> tuple[str, list[str]]:
        """Replace isinstance chains with match/case (3+ types)."""
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return source, []

        lines = source.splitlines(keepends=True)
        changes: list[str] = []

        for node in ast.walk(tree):
            if not isinstance(node, ast.If):
                continue

            # Check for an isinstance chain.
            chain: list[ast.If] = []
            current: ast.If | None = node
            while current and isinstance(current, ast.If):
                # Check if test is isinstance(x, Type)
                if (
                    isinstance(current.test, ast.Call)
                    and isinstance(current.test.func, ast.Name)
                    and current.test.func.id == "isinstance"
                    and len(current.test.args) == 2
                ):
                    chain.append(current)
                    if len(current.orelse) == 1 and isinstance(
                        current.orelse[0], ast.If
                    ):
                        current = current.orelse[0]
                    else:
                        break
                else:
                    break

            if len(chain) < 3:
                continue

            # Extract the variable and types.
            first_test = chain[0].test
            if not isinstance(first_test, ast.Call) or len(first_test.args) != 2:
                continue
            var_node = first_test.args[0]
            if isinstance(var_node, ast.Name):
                var_name = var_node.id
            else:
                continue

            # Find end of chain.
            last = chain[-1]
            end_line = last.end_lineno or last.lineno

            # Build match/case.
            indent = " " * (node.col_offset)
            body_indent = indent + "    "
            case_indent = body_indent + "    "

            parts: list[str] = [f"{indent}match {var_name}:\n"]
            for item in chain:
                if not isinstance(item.test, ast.Call) or len(item.test.args) != 2:
                    return source, []
                type_node = item.test.args[1]
                if isinstance(type_node, ast.Name):
                    pattern = type_node.id
                elif isinstance(type_node, ast.Attribute):
                    pattern = ast.dump(type_node)
                else:
                    pattern = ast.dump(type_node)

                body_lines: list[str] = []
                for stmt in item.body:
                    start = stmt.lineno - 1
                    end = stmt.end_lineno or stmt.lineno
                    for i in range(start, end):
                        body_lines.append(f"{case_indent}{lines[i].lstrip()}")

                parts.append(f"{body_indent}case {pattern}:\n")
                parts.extend(body_line + "\n" for body_line in body_lines)

            # Handle else.
            if len(last.orelse) > 0 and not isinstance(last.orelse[0], ast.If):
                parts.append(f"{body_indent}case _:\n")
                for stmt in last.orelse:
                    start = stmt.lineno - 1
                    end = stmt.end_lineno or stmt.lineno
                    for i in range(start, end):
                        parts.append(f"{case_indent}{lines[i].lstrip()}\n")

            replacement = "".join(parts)
            lines[node.lineno - 1 : end_line] = [replacement]
            changes.append(
                f"converted isinstance chain to match/case (line {node.lineno})"
            )

        if changes:
            return "".join(lines), changes
        return source, []

    @staticmethod
    def suppress_try_except_pass(
        source: str, filename: str = ""
    ) -> tuple[str, list[str]]:
        """Replace try/except/pass with contextlib.suppress."""
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return source, []

        lines = source.splitlines(keepends=True)
        changes: list[str] = []

        # Find try/except/pass blocks and rewrite them.
        replacements: list[tuple[int, int, str]] = []

        for node in ast.walk(tree):
            if not isinstance(node, ast.Try):
                continue
            for handler in node.handlers:
                if not (
                    handler.type is None
                    and len(handler.body) == 1
                    and isinstance(handler.body[0], ast.Pass)
                ):
                    continue
                # Get the try body.
                indent = " " * (node.col_offset)
                body_indent = indent + "    "

                # Get exception type from handler.
                exc_type = "Exception"
                if isinstance(handler.type, ast.Name):
                    exc_type = handler.type.id
                elif isinstance(handler.type, ast.Attribute):
                    exc_type = ast.dump(handler.type)

                # Build with suppress statement.
                try_body_lines: list[str] = []
                for stmt in node.body:
                    start = stmt.lineno - 1
                    end = stmt.end_lineno or stmt.lineno
                    for i in range(start, end):
                        try_body_lines.append(f"{body_indent}{lines[i].lstrip()}")

                suppress_stmt = f"{indent}with suppress({exc_type}):\n"
                suppress_body = "".join(f"{line}\n" for line in try_body_lines)

                end_line = handler.end_lineno or handler.lineno
                replacement = suppress_stmt + suppress_body
                replacements.append((node.lineno - 1, end_line, replacement))
                changes.append(f"replaced try/except/pass with suppress({exc_type})")

        # Apply replacements in reverse order.
        for start, end, replacement in reversed(replacements):
            lines[start:end] = [replacement]

        # Add contextlib.suppress import if needed.
        if changes and "from contextlib import suppress" not in "".join(lines):
            lines.insert(0, "from contextlib import suppress\n")
            changes.append("added: from contextlib import suppress")

        if changes:
            return "".join(lines), changes
        return source, []

    @staticmethod
    def fix_mutable_defaults(source: str, filename: str = "") -> tuple[str, list[str]]:
        """Fix mutable default arguments: def f(x=[]) → def f(x=None) + x = x or []."""
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return source, []

        lines = source.splitlines(keepends=True)
        changes: list[str] = []

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue

            # Find mutable defaults.
            for i, default in enumerate(node.args.defaults):
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    # Get the argument name.
                    arg_index = len(node.args.args) - len(node.args.defaults) + i
                    if arg_index < 0 or arg_index >= len(node.args.args):
                        continue
                    arg = node.args.args[arg_index]
                    arg_name = arg.arg

                    # Replace default with None.
                    node.args.defaults[i] = ast.Constant(value=None)

                    # Add initialization in function body.
                    if not isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        continue
                    init = (
                        f"    {arg_name} = {arg_name} if {arg_name} is not None "
                        f"else {ast.unparse(default)}\n"
                    )

                    # Insert after docstring or at start.
                    insert_pos = node.body[0].lineno - 1 if node.body else 0
                    if (
                        node.body
                        and isinstance(node.body[0], ast.Expr)
                        and isinstance(node.body[0].value, ast.Constant)
                    ):
                        insert_pos = 1

                    lines.insert(insert_pos, init)
                    changes.append(f"fixed mutable default for {arg_name}")

        if changes:
            return "".join(lines), changes
        return source, []

    @staticmethod
    def modernize_syntax(source: str, filename: str = "") -> tuple[str, list[str]]:
        """Modernize syntax using pyupgrade."""
        try:
            import pyupgrade

            result = pyupgrade.fix_code(
                source,
                pyupgrade._main._fix_py311_plus,
            )
            changes = []
            if result != source:
                changes.append("modernized syntax via pyupgrade")
            return result, changes
        except (ImportError, AttributeError):
            return source, []
