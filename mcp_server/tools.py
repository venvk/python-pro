#!/usr/bin/env python3
# mcp_server/tools.py
from __future__ import annotations

from ast import Constant, Dict, List, Set, Tuple, literal_eval, parse
from json import dumps
from pathlib import Path

from cli.annotation_fixer import AnnotationReporter, MissingAnnotation
from cli.linters import run_linters, run_linters_batch
from cli.models import FileReport, LinterResult, LintError
from cli.optimizations import (
    mcp_cache,
)
from cli.performance import PerformanceAnalyzer
from cli.pipeline import DeterministicPipeline, PipelineResult
from cli.profiler import (
    clear_stats,
    format_bytes,
    get_memory_stats,
    get_timing_stats,
    object_weight,
)
from cli.runner import TestRunner
from cli.runtime import FileRunner, RuntimeExecutor, RuntimeProfile
from cli.smart_context import SmartContextBuilder
from cli.type_analyzer import FileAnalysis, TypeAnalyzer, generate_docstring
from cli.validator import PythonProValidator, ValidationReport
from memory import PatternStorage


class ReportFormatter:
    """Formats FileReport for text and JSON output."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def to_text(report: FileReport) -> str:
        """Convert report to compact text format."""
        if not report.has_errors:
            return f"{report.file}: no errors found"
        lines: list[str] = [
            f"{report.file}: {report.total_errors} errors",
        ]
        error: LintError
        for error in report.all_errors():
            lines.append(f"  {error.compact}")
        return "\n".join(lines)

    @staticmethod
    def to_dict(report: FileReport) -> dict[str, object]:
        """Convert report to dictionary."""
        return {
            "file": report.file,
            "total_errors": report.total_errors,
            "errors": [
                {
                    "line": e.line,
                    "col": e.col,
                    "code": e.code,
                    "message": e.message,
                    "linter": e.linter,
                    "severity": e.severity.value,
                }
                for e in report.all_errors()
            ],
        }

    @staticmethod
    def to_json(report: FileReport) -> str:
        """Convert report to JSON string."""
        return dumps(ReportFormatter.to_dict(report), indent=2)


class MCPTools:
    """MCP tool implementations for python-pro."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def _str_list(value: object) -> list[str]:
        """Coerce a tool argument to a list of strings."""
        if isinstance(value, str):
            return [value]
        return [str(v) for v in value] if isinstance(value, list) else []

    @staticmethod
    def _as_int(value: object, default: int = 0) -> int:
        """Coerce a tool argument to int."""
        return value if isinstance(value, int) else default

    @staticmethod
    async def lint_and_fix(
        file_path: str,
        linters: list[str] | None = None,
    ) -> str:
        """Run linters + auto-fix pipeline. Returns lint report + residue."""
        # Run fix first (codemods + ruff + black).
        fix_result: PipelineResult = await DeterministicPipeline.run(file_path)
        fix_summary: str = fix_result.summary()

        # Then run linters for full report.
        results: list[LinterResult] = await run_linters(file_path, linters)
        report: FileReport = FileReport(file=file_path, results=results)
        lint_text: str = ReportFormatter.to_text(report)

        # Combine: lint report first, then residue.
        parts: list[str] = []
        if lint_text:
            parts.append(lint_text)
        if fix_summary:
            parts.append(f"\nResidue after auto-fix:\n{fix_summary}")
        elif fix_result.outcome.changed:
            parts.append(f"\nAuto-fix applied: {file_path}")
        return "\n".join(parts) if parts else f"{file_path}: clean"

    @staticmethod
    async def lint_file(
        file_path: str,
        linters: list[str] | None = None,
    ) -> str:
        """Run linters on a file and return text report."""
        results: list[LinterResult] = await run_linters(
            file_path,
            linters,
        )
        report: FileReport = FileReport(
            file=file_path,
            results=results,
        )
        return ReportFormatter.to_text(report)

    @staticmethod
    async def fix_file(file_path: str) -> str:
        """Run the deterministic pipeline; return only the unfixable residue."""
        result: PipelineResult = await DeterministicPipeline.run(file_path)
        summary: str = result.summary()
        if summary:
            return summary
        note: str = "changed" if result.outcome.changed else "already clean"
        return f"{file_path}: no issues after auto-fix ({note})"

    @staticmethod
    @mcp_cache(ttl=5.0)
    def check_syntax(file_path: str) -> str:
        """Check syntax of a file."""
        try:
            compile(
                Path(file_path).read_text(),
                file_path,
                "exec",
            )
            return f"{file_path}: syntax OK"
        except SyntaxError as exc:
            return f"{file_path}: {exc}"

    @staticmethod
    async def lint_batch(
        file_paths: list[str],
    ) -> str:
        """Lint multiple files and return combined report."""
        all_results: dict[str, list[LinterResult]] = await run_linters_batch(file_paths)
        lines: list[str] = []
        total: int = 0
        fp: str
        results: list[LinterResult]
        for fp, results in all_results.items():
            report: FileReport = FileReport(
                file=fp,
                results=results,
            )
            total += report.total_errors
            lines.append(ReportFormatter.to_text(report))
            lines.append("")

        header: str = f"Batch: {len(file_paths)} files, {total} total errors"
        return header + "\n\n" + "\n".join(lines)

    @staticmethod
    @mcp_cache(ttl=5.0)
    def validate_file(file_path: str) -> str:
        """Validate file against python-pro rules."""
        report: ValidationReport = PythonProValidator.validate(
            Path(file_path),
        )
        if not report.issues:
            return f"{file_path}: all rules passed"

        lines: list[str] = [f"{file_path}: {len(report.issues)} issues"]
        issue: object
        for issue in report.issues:
            icon: str = "❌" if issue.severity == "error" else "⚠️"
            lines.append(f"  {icon} Line {issue.line}: [{issue.rule}] {issue.message}")
        return "\n".join(lines)

    @staticmethod
    @mcp_cache(ttl=5.0)
    def validate_batch(file_paths: list[str]) -> str:
        """Validate multiple files against python-pro rules."""
        all_issues: int = 0
        lines: list[str] = []

        fp: str
        for fp in file_paths:
            report: ValidationReport = PythonProValidator.validate(
                Path(fp),
            )
            if report.issues:
                all_issues += len(report.issues)
                lines.append(f"\n{fp}: {len(report.issues)} issues")
                issue: object
                for issue in report.issues:
                    icon: str = "❌" if issue.severity == "error" else "⚠️"
                    lines.append(
                        f"  {icon} Line {issue.line}: [{issue.rule}] {issue.message}"
                    )

        header: str = f"Batch: {len(file_paths)} files, {all_issues} total issues"
        return header + "\n".join(lines)

    @staticmethod
    @mcp_cache(ttl=5.0)
    def analyze_types(file_path: str) -> str:
        """Analyze types in a Python file."""
        analysis: FileAnalysis = TypeAnalyzer.analyze(Path(file_path))

        lines: list[str] = [f"File: {analysis.file}"]
        lines.append(f"Classes: {len(analysis.classes)}")
        lines.append(f"Functions: {len(analysis.functions)}")
        lines.append(f"Variables: {len(analysis.variables)}")
        lines.append("")

        if analysis.classes:
            lines.append("Classes:")
            cls: object
            for cls in analysis.classes:
                lines.append(f"  {cls.name} (line {cls.line})")
                method: object
                for method in cls.methods:
                    args_str: str = ", ".join(
                        [
                            f"{a[0]}: {a[1]}"
                            for a in method.args
                            if a[0] not in ("self", "cls")
                        ]
                    )
                    lines.append(
                        f"    {method.name}({args_str}) -> {method.return_type}"
                    )

        if analysis.functions:
            lines.append("Functions:")
            func: object
            for func in analysis.functions:
                args_str = ", ".join(
                    [
                        f"{a[0]}: {a[1]}"
                        for a in func.args
                        if a[0] not in ("self", "cls")
                    ]
                )
                lines.append(f"  {func.name}({args_str}) -> {func.return_type}")

        return "\n".join(lines)

    @staticmethod
    def generate_docstrings(file_path: str) -> str:
        """Generate docstrings with type info for a file."""
        analysis: FileAnalysis = TypeAnalyzer.analyze(Path(file_path))

        lines: list[str] = []
        func: object
        for func in analysis.functions:
            docstring: str = generate_docstring(func)
            if docstring:
                args_str: str = ", ".join(
                    [a[0] for a in func.args if a[0] not in ("self", "cls")]
                )
                lines.append(f"def {func.name}({args_str}):")
                lines.append('    """')
                lines.append(f"    {docstring}")
                lines.append('    """')
                lines.append("")

        return "\n".join(lines) if lines else "No docstrings to generate"

    @staticmethod
    @mcp_cache(ttl=5.0)
    def check_annotations(file_path: str) -> str:
        """Report variables missing type annotations (no file writes)."""
        issues: list[MissingAnnotation] = AnnotationReporter.check_file(
            Path(file_path),
        )
        if not issues:
            return f"{file_path}: all variables annotated"
        lines: list[str] = [
            f"{file_path}: {len(issues)} missing annotations",
        ]
        issue: MissingAnnotation
        for issue in issues:
            hint: str = f" -> {issue.suggestion}" if issue.suggestion else ""
            lines.append(f"  line {issue.line}: {issue.name} [{issue.scope}]{hint}")
        return "\n".join(lines)

    @staticmethod
    def get_patterns(min_count: int = 1) -> str:
        """Report frequent linter error patterns learned by the hook."""
        frequent: list[dict[str, object]] = PatternStorage.get_frequent(
            min_count,
        )
        if not frequent:
            return "No recorded error patterns yet"
        lines: list[str] = [f"{len(frequent)} recorded patterns:"]
        entry: dict[str, object]
        for entry in sorted(frequent, key=lambda e: -MCPTools._as_int(e["count"])):
            lines.append(
                f"  {entry['linter']} {entry['code']}: "
                f"{entry['message']} (seen {entry['count']}x)"
            )
        return "\n".join(lines)

    @staticmethod
    async def fix_batch(file_paths: list[str]) -> str:
        """Fix multiple files in parallel; return per-file residue."""
        results: list[PipelineResult] = await DeterministicPipeline.run_batch(
            file_paths
        )
        total: int = sum(r.residual_count for r in results)
        lines: list[str] = []
        res: PipelineResult
        for res in results:
            lines.append(res.summary() or f"{res.file}: clean after auto-fix")
        header: str = (
            f"Batch: {len(file_paths)} files, {total} issue(s) remain after auto-fix"
        )
        return header + "\n\n" + "\n".join(lines)

    @staticmethod
    async def summary(file_path: str) -> str:
        """One-line status for a file (token-saver)."""
        result: PipelineResult = await DeterministicPipeline.run(file_path, fix=False)
        return result.one_line()

    @staticmethod
    async def smart_context(file_path: str) -> str:
        """Run ALL checks, return compact context + actions."""
        compact: str = await SmartContextBuilder.build_compact(file_path)
        if not compact:
            return f"{file_path}: all checks passed"
        return compact

    @staticmethod
    async def smart_context_actions(file_path: str) -> str:
        """Run ALL checks, return compact context + suggested actions."""
        compact, actions = await SmartContextBuilder.build_with_actions(file_path)
        parts: list[str] = []
        if compact:
            parts.append(compact)
        if actions:
            parts.append("Suggested actions:")
            for action in actions:
                parts.append(f"  - {action}")
        if not parts:
            return f"{file_path}: all checks passed"
        return "\n".join(parts)

    @staticmethod
    async def run_tests(target: str, expression: str | None = None) -> str:
        """Run tests for a file or directory, discovering related tests."""
        if Path(target).is_file():
            # Auto-discover tests for this file.
            return await SmartContextBuilder.run_tests(target, expression)
        return await TestRunner.run(target, expression)

    @staticmethod
    @mcp_cache(ttl=5.0)
    def profile_file(file_path: str) -> str:
        """Full AST-based performance profile of a file."""
        profile = PerformanceAnalyzer.analyze(file_path)
        return profile.to_compact()

    @staticmethod
    @mcp_cache(ttl=5.0)
    def profile_file_actions(file_path: str) -> str:
        """Performance profile + suggested actions."""
        profile = PerformanceAnalyzer.analyze(file_path)
        parts: list[str] = [profile.to_compact()]
        actions: list[str] = profile.to_actions()
        if actions:
            parts.append("Optimizations:")
            for a in actions:
                parts.append(f"  → {a}")
        return "\n".join(parts)

    @staticmethod
    @mcp_cache(ttl=5.0)
    def import_weights(file_path: str) -> str:
        """Import weight analysis sorted by heaviest."""
        weights = PerformanceAnalyzer.import_weights(file_path)
        if not weights:
            return f"{file_path}: no imports"
        lines: list[str] = [f"{file_path}: {len(weights)} imports"]
        for w in weights:
            origin: str = "stdlib" if w.is_stdlib else "THIRD-PARTY"
            lines.append(f"  {w.module} ({origin}) ~{format_bytes(w.estimated_weight)}")
        return "\n".join(lines)

    @staticmethod
    @mcp_cache(ttl=5.0)
    def function_weights(file_path: str) -> str:
        """Function weight analysis sorted by complexity."""
        weights = PerformanceAnalyzer.function_weights(file_path)
        if not weights:
            return f"{file_path}: no functions"
        lines: list[str] = [f"{file_path}: {len(weights)} functions"]
        for w in weights:
            lines.append(f"  {w}")
        return "\n".join(lines)

    @staticmethod
    @mcp_cache(ttl=5.0)
    def file_weight(file_path: str) -> str:
        """Complete weight breakdown for a file."""
        info = PerformanceAnalyzer.file_weight(file_path)
        lines: list[str] = [
            f"{info['file']}:",
            f"  size: {info['size_human']} ({info['lines']} lines)",
            f"  imports: {info['imports']} ({info['third_party']} third-party)",
            f"  import weight: {info['import_weight']}",
            f"  functions: {info['functions']}, classes: {info['classes']}",
            f"  global vars: {info['global_vars']}",
            f"  max nesting: {info['max_depth']}",
            f"  total complexity: {info['total_cc']}",
        ]
        return "\n".join(lines)

    @staticmethod
    def get_timing(name: str | None = None) -> str:
        """Get timing stats from @timed decorators."""
        stats = get_timing_stats(name)
        if not stats:
            return "No timing data collected"
        lines: list[str] = [f"{len(stats)} timing record(s):"]
        for s in stats[:20]:
            lines.append(f"  {s}")
        return "\n".join(lines)

    @staticmethod
    def get_memory_stats(name: str | None = None) -> str:
        """Get memory stats from @track_memory decorators."""
        stats = get_memory_stats(name)
        if not stats:
            return "No memory data collected"
        lines: list[str] = [f"{len(stats)} memory record(s):"]
        for s in stats[:20]:
            lines.append(f"  {s}")
        return "\n".join(lines)

    @staticmethod
    def clear_profiler_stats() -> str:
        """Clear all collected profiling data."""
        clear_stats()
        return "Profiler stats cleared"

    @staticmethod
    def object_weight(obj_repr: str) -> str:
        """Estimate memory weight of a Python literal expression."""
        try:
            tree = parse(obj_repr, mode="eval")
            # Only support literals.
            if not isinstance(
                tree.body,
                (
                    Constant,
                    List,
                    Dict,
                    Set,
                    Tuple,
                ),
            ):
                return (
                    "Only literal expressions supported "
                    "(str, int, list, dict, set, tuple)"
                )
            obj = literal_eval(tree.body)
            w: int = object_weight(obj)
            return f"{obj_repr}: ~{format_bytes(w)}"
        except (ValueError, SyntaxError, TypeError) as exc:
            return f"Error: {exc}"

    @staticmethod
    def run_and_capture(file_path: str) -> str:
        """Execute a Python file and capture all runtime errors."""
        return FileRunner.run(file_path)

    @staticmethod
    def test_function(
        file_path: str,
        function_name: str,
        args: list[str] | None = None,
        kwargs: dict[str, str] | None = None,
    ) -> str:
        """Execute a specific function and return result."""
        return FileRunner.run_function(file_path, function_name, args, kwargs)

    @staticmethod
    def check_syntax_with_context(file_path: str) -> str:
        """Check syntax with source context on error."""
        return FileRunner.check_syntax(file_path)

    @staticmethod
    def check_types_runtime(file_path: str) -> str:
        """Run file and capture type-related runtime errors."""
        profile: RuntimeProfile = RuntimeExecutor.execute_file(file_path)
        type_errors: list[str] = []
        for e in profile.errors:
            if e.error_type in ("TypeError", "AttributeError", "NameError"):
                type_errors.append(e.to_compact())
        if not type_errors:
            return f"{file_path}: no type errors at runtime"
        return "\n".join(type_errors)
