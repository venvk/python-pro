#!/usr/bin/env python3
# cli/codemods.py — Auto-refactor: AST transformations that write back to files.

from __future__ import annotations

from ast import (
    AsyncFunctionDef,
    Attribute,
    ClassDef,
    Constant,
    Expr,
    FunctionDef,
    Name,
    Pass,
    Store,
    parse,
    walk,
)
from dataclasses import dataclass, field
from difflib import unified_diff
from io import StringIO
from os import environ
from pathlib import Path
from tokenize import OP, generate_tokens

from cli.control_flow import ControlFlowTransforms
from cli.file_tools import CodeFormatter, DeadCodeAnalyzer, ImportSorter
from cli.file_tools import DeadCodeResult as DeadCodeResult
from cli.file_tools import FormatResult as FormatResult
from cli.file_tools import ImportSortResult as ImportSortResult
from cli.syntax_transforms import SyntaxTransforms

__all__ = [
    "CodeFormatter",
    "CodemodResult",
    "Codemods",
    "DeadCodeAnalyzer",
    "ImportSorter",
]


@dataclass(slots=True)
class CodemodResult:
    """Result of a codemod transformation."""

    file: str
    changes: list[str] = field(default_factory=list)
    applied: bool = False
    diff: str = ""

    @property
    def count(self) -> int:
        return len(self.changes)

    def to_compact(self) -> str:
        if not self.applied:
            return f"{self.file}: no changes"
        return f"{self.file}: {self.count} codemod(s) applied"

    def to_diff(self) -> str:
        return self.diff


def _valid_source(source: str) -> bool:
    try:
        compile(source, "<codemod>", "exec", dont_inherit=True)
    except (SyntaxError, ValueError):
        return False
    return True


class CodemodEngine:
    """Apply AST transformations and write back to files."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def _read_source(file_path: str) -> str:
        try:
            return Path(file_path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return ""

    @staticmethod
    def _write_source(file_path: str, source: str) -> None:
        Path(file_path).write_text(source, encoding="utf-8")

    @staticmethod
    def _make_diff(old: str, new: str, file_path: str) -> str:
        old_lines = old.splitlines(keepends=True)
        new_lines = new.splitlines(keepends=True)
        return "".join(
            unified_diff(
                old_lines,
                new_lines,
                fromfile=f"a/{file_path}",
                tofile=f"b/{file_path}",
            )
        )

    @staticmethod
    def apply_all(
        file_path: str,
        dry_run: bool = True,
    ) -> CodemodResult:
        """Apply all codemods to a file. Returns result with diff."""
        source = CodemodEngine._read_source(file_path)
        if not source or not _valid_source(source):
            return CodemodResult(file=file_path)

        result = CodemodResult(file=file_path)
        modified = source

        # Apply codemods in order.
        for codemod in [
            Codemods.remove_unused_imports,
            Codemods.sort_imports,
            Codemods.add_future_annotations,
            Codemods.add_slots,
            Codemods.replace_bare_except,
            Codemods.replace_isinstance_chain,
            Codemods.suppress_try_except_pass,
            Codemods.fix_mutable_defaults,
            Codemods.modernize_syntax,
        ]:
            new_source, changes = codemod(modified)
            if changes and _valid_source(new_source):
                modified = new_source
                result.changes.extend(changes)

        if modified != source:
            result.applied = True
            result.diff = CodemodEngine._make_diff(source, modified, file_path)
            if not dry_run:
                CodemodEngine._write_source(file_path, modified)

        return result


class Codemods(SyntaxTransforms, ControlFlowTransforms):
    """Collection of AST-based codemods."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def apply(file_path: Path | str, dry_run: bool = False) -> list[str]:
        """Apply all codemods to a file. Returns list of changes applied."""
        path = Path(file_path) if isinstance(file_path, str) else file_path
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return []

        if not _valid_source(source):
            return []
        all_changes: list[str] = []
        modified = source

        for codemod in [
            Codemods._add_shebang,
            Codemods._add_path_comment,
            Codemods.add_future_annotations,
            Codemods.add_slots,
            Codemods._add_return_none,
            Codemods.replace_bare_except,
            Codemods.suppress_try_except_pass,
            Codemods._rewrite_contextlib_suppress,
            Codemods.modernize_type_annotations,
            Codemods.convert_ifelif_to_matchcase,
        ]:
            new_source, changes = codemod(modified, path.name)
            if changes and _valid_source(new_source):
                modified = new_source
                all_changes.extend(changes)

        if modified != source and not dry_run:
            path.write_text(modified, encoding="utf-8")

        return all_changes

    @staticmethod
    def _add_shebang(source: str, filename: str = "") -> tuple[str, list[str]]:
        """Add shebang if missing."""
        if source.startswith("#!/"):
            return source, []
        return "#!/usr/bin/env python3\n" + source, ["shebang"]

    @staticmethod
    def _add_path_comment(source: str, filename: str = "") -> tuple[str, list[str]]:
        """Add a `# <filename>` comment after the shebang if none exists."""
        if not filename:
            return source, []
        lines = source.splitlines(keepends=True)
        if not (lines and lines[0].startswith("#!")):
            return source, []
        # Skip if an early comment already names this file (any path form,
        # e.g. the convention `# pkg/<name> — description`).
        base: str = filename.rsplit("/", 1)[-1]
        for existing in lines[1:4]:
            text: str = existing.lstrip()
            if text.startswith("#") and base in text:
                return source, []
        lines.insert(1, f"# {filename}\n")
        return "".join(lines), [f"path_comment:{filename}"]

    @staticmethod
    def _add_return_none(source: str, filename: str = "") -> tuple[str, list[str]]:
        """Add -> None to __init__ methods missing return type."""
        try:
            tree = parse(source)
        except SyntaxError:
            return source, []

        lines = source.splitlines(keepends=True)
        changes: list[str] = []

        for node in walk(tree):
            if (
                isinstance(node, (FunctionDef, AsyncFunctionDef))
                and node.name == "__init__"
                and node.returns is None
            ):
                start = node.lineno - 1
                signature = "".join(lines[start : node.body[0].lineno])
                depth = 0
                for token in generate_tokens(StringIO(signature).readline):
                    if token.type != OP:
                        continue
                    if token.string == "(":
                        depth += 1
                    elif token.string == ")":
                        depth -= 1
                        if depth == 0:
                            row, col = token.end
                            index = start + row - 1
                            line = lines[index]
                            lines[index] = line[:col] + " -> None" + line[col:]
                            changes.append("added -> None to __init__")
                            break

        if changes:
            return "".join(lines), changes
        return source, []

    @staticmethod
    def _rewrite_contextlib_suppress(
        source: str, filename: str = ""
    ) -> tuple[str, list[str]]:
        """Rewrite `import contextlib` + `contextlib.suppress(...)` to direct import."""
        if "import contextlib" not in source:
            return source, []
        if "contextlib.suppress(" not in source:
            return source, []

        # Add `from contextlib import suppress` import.
        lines = source.splitlines(keepends=True)
        new_lines: list[str] = []
        import_added = False

        for line in lines:
            stripped = line.strip()
            if stripped == "import contextlib" and not import_added:
                new_lines.append("from contextlib import suppress\n")
                import_added = True
            elif stripped == "import contextlib" and import_added:
                # Remove duplicate import.
                continue
            else:
                new_lines.append(line)

        # Rewrite usage.
        result = "".join(new_lines)
        result = result.replace("contextlib.suppress(", "suppress(")

        if import_added:
            return result, ["rewrote contextlib.suppress as suppress"]
        return source, []

    @staticmethod
    def remove_unused_imports(source: str) -> tuple[str, list[str]]:
        """Remove unused imports using autoflake."""
        try:
            from autoflake import fix_code

            result = fix_code(
                source,
                remove_all_unused_imports=True,
                remove_unused_variables=True,
            )
            changes: list[str] = []
            if result != source:
                old_lines = set(source.splitlines())
                new_lines = set(result.splitlines())
                removed = old_lines - new_lines
                for line in removed:
                    stripped = line.strip()
                    if stripped.startswith(("import ", "from ")):
                        changes.append(f"removed: {stripped}")
            return result, changes
        except ImportError:
            return source, []

    @staticmethod
    def sort_imports(source: str) -> tuple[str, list[str]]:
        """Sort imports using isort."""
        try:
            from isort import code

            result = code(source, profile="black")
            changes: list[str] = []
            if result != source:
                changes.append("sorted imports")
            return result, changes
        except ImportError:
            return source, []

    @staticmethod
    def add_future_annotations(
        source: str, filename: str = ""
    ) -> tuple[str, list[str]]:
        """Add `from __future__ import annotations` if missing."""
        if "from __future__ import annotations" in source:
            return source, []

        lines = source.splitlines(keepends=True)
        insert_pos = 0

        # Find position after shebang and encoding declaration.
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("#") or stripped == "":
                insert_pos = i + 1
            elif stripped.startswith(('"""', "'''")):
                # Skip docstring.
                if stripped.count('"""') == 1 or stripped.count("'''") == 1:
                    for j in range(i + 1, len(lines)):
                        if '"""' in lines[j] or "'''" in lines[j]:
                            insert_pos = j + 1
                            break
                else:
                    insert_pos = i + 1
                break
            elif stripped.startswith("from __future__"):
                return source, []  # Already has it.
            else:
                break

        new_line = "from __future__ import annotations\n\n"
        lines.insert(insert_pos, new_line)
        return "".join(lines), ["future_annotations"]

    @staticmethod
    def _class_body_insert_index(node: ClassDef) -> int:
        """0-based line index to insert a slots line at (after any docstring)."""
        first = node.body[0]
        if (
            isinstance(first, Expr)
            and isinstance(first.value, Constant)
            and isinstance(first.value.value, str)
        ):
            return first.end_lineno or first.lineno
        return first.lineno - 1

    @staticmethod
    def add_slots(source: str, filename: str = "") -> tuple[str, list[str]]:
        """Add __slots__ to non-dataclass classes that are missing it."""
        if environ.get("PYTHON_PRO_ADD_SLOTS") != "1":
            return source, []
        try:
            tree = parse(source)
        except SyntaxError:
            return source, []

        lines = source.splitlines(keepends=True)
        changes: list[str] = []
        insertions: list[tuple[int, str]] = []

        for node in walk(tree):
            if not isinstance(node, ClassDef):
                continue

            # Skip dataclasses: @dataclass(slots=True) generates __slots__ itself,
            # and a manual __slots__ there is a TypeError at class creation.
            if node.decorator_list or node.bases or node.keywords or node.col_offset:
                continue

            methods = [
                m for m in node.body if isinstance(m, (FunctionDef, AsyncFunctionDef))
            ]
            if len(methods) < 2 or any(m.decorator_list for m in methods):
                continue
            if any(
                not isinstance(item, (FunctionDef, AsyncFunctionDef, Expr, Pass))
                for item in node.body
            ):
                continue
            if any(
                isinstance(expr, Attribute) and isinstance(expr.ctx, Store)
                for method in methods
                if method.name != "__init__"
                for expr in walk(method)
            ):
                continue

            # Collect instance attributes assigned as self.<name> = ... in __init__.
            attrs: list[str] = []
            seen: set[str] = set()
            for method in methods:
                if method.name != "__init__":
                    continue
                for stmt in walk(method):
                    if (
                        isinstance(stmt, Attribute)
                        and isinstance(stmt.ctx, Store)
                        and isinstance(stmt.value, Name)
                        and stmt.value.id == "self"
                        and stmt.attr not in seen
                    ):
                        seen.add(stmt.attr)
                        attrs.append(stmt.attr)

            if attrs:
                body: str = ", ".join(repr(a) for a in attrs)
                slots_line = f"    __slots__: tuple[str, ...] = ({body},)\n"
            else:
                # Namespace / static-only class: no instance state.
                slots_line = "    __slots__: tuple[str, ...] = ()\n"

            insertions.append((Codemods._class_body_insert_index(node), slots_line))
            changes.append(f"added __slots__ to {node.name}")

        # Apply insertions bottom-up so earlier indices stay valid.
        for index, slots_line in sorted(insertions, reverse=True):
            lines.insert(index, slots_line)

        return "".join(lines), changes

    @staticmethod
    def replace_bare_except(source: str, filename: str = "") -> tuple[str, list[str]]:
        """Replace bare `except:` with `except Exception:`."""
        changes: list[str] = []
        result = source

        # Simple regex-like replacement.
        lines = result.splitlines(keepends=True)
        new_lines: list[str] = []
        for line in lines:
            stripped = line.strip()
            if stripped == "except:" or stripped == "except :":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}except Exception:\n")
                changes.append("replaced bare except")
            else:
                new_lines.append(line)

        return "".join(new_lines), changes
