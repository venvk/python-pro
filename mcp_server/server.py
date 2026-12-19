#!/usr/bin/env python3
# mcp_server/server.py — MCP tools for python-pro linting and skill detection.

from __future__ import annotations

from asyncio import run, to_thread
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as package_version
from json import dumps, loads
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from cli.codegen import CodeGenEngine
from cli.codegraph import CodeGraph
from cli.codemods import CodeFormatter, CodemodEngine, DeadCodeAnalyzer, ImportSorter
from cli.constants import project_root
from cli.deps import StdlibFirstChecker
from cli.metrics import ComplexityAnalyzer
from cli.optimizations import (
    ast_cache_stats,
    detect_refactor_opportunities,
    get_stale_files,
    mcp_cache_clear,
    metrics_summary,
    parse_ast_cached,
    profiling_disable,
    profiling_enable,
    profiling_is_enabled,
    profiling_snapshot,
)
from cli.outline import Outline
from cli.pre_commit import PreCommitFixer
from cli.prompts import (
    SKILL_INSTRUCTIONS,
    DeadCodePromptBuilder,
    PromptBuilder,
    RefactorPromptBuilder,
    get_instruction,
)
from cli.scaffolder import Scaffolder
from cli.security import SecurityScanner
from cli.smart_context import SmartContextBuilder
from mcp_server.catalog import tool_catalog
from mcp_server.tools import MCPTools
from mcp_server.tools import ReportFormatter as ReportFormatter
from skills.detector import CodeAnalyzer, SkillDetector


def _package_version() -> str:
    """Report the installed package version, falling back to the manifest value."""
    try:
        return package_version("python-pro-mcp")
    except PackageNotFoundError:
        manifest: Path = Path(__file__).parents[1] / "manifest.json"
        version: str = loads(manifest.read_text(encoding="utf-8"))["version"]
        return version


app: Server = Server("python-pro", version=_package_version())


def _get_graph(file_path: str) -> CodeGraph:
    """Load the up-to-date graph of the project that contains a file."""
    return CodeGraph.load(root=project_root(Path(file_path)))


def _bandit_report(file_path: str) -> str:
    """Run Bandit and format what it found."""
    result = PreCommitFixer.fix_security(file_path)
    if result.errors:
        raise ValueError("; ".join(result.errors))
    if not result.skipped:
        return f"{file_path}: Bandit found no issues"
    return "\n".join(
        [f"{file_path}: Bandit found {len(result.skipped)} issue(s)"]
        + [f"  {issue}" for issue in result.skipped]
    )


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return tool_catalog()


@app.call_tool()
async def call_tool(
    name: str,
    arguments: dict[str, object],
) -> list[TextContent]:
    """Handle MCP tool calls."""
    if (
        name in {"lint_batch", "fix_batch", "validate_batch"}
        and len(MCPTools._str_list(arguments["file_paths"])) > 500
    ):
        raise ValueError("Batch limit is 500 files")
    match name:
        case "lint_and_fix":
            file_path: str = str(arguments["file_path"])
            linters: list[str] | None = (
                MCPTools._str_list(arguments.get("linters")) or None
            )
            text: str = await MCPTools.lint_and_fix(file_path, linters)
            return [TextContent(type="text", text=text)]

        case "lint_file":
            file_path = str(arguments["file_path"])
            linters = MCPTools._str_list(arguments.get("linters")) or None
            text = await MCPTools.lint_file(file_path, linters)
            return [TextContent(type="text", text=text)]

        case "fix_file":
            file_path = str(arguments["file_path"])
            text = await MCPTools.fix_file(file_path)
            return [TextContent(type="text", text=text)]

        case "check_syntax":
            file_path = str(arguments["file_path"])
            text = MCPTools.check_syntax(file_path)
            return [TextContent(type="text", text=text)]

        case "lint_batch":
            file_paths: list[str] = MCPTools._str_list(arguments["file_paths"])
            text = await MCPTools.lint_batch(file_paths)
            return [TextContent(type="text", text=text)]

        case "get_skills":
            file_path = str(arguments["file_path"])
            # Get analysis from CodeAnalyzer.
            analysis: dict[str, object] = CodeAnalyzer.analyze(file_path)
            skills: list[str] = MCPTools._str_list(analysis["active_skills"])
            # Get rules from SkillDetector.
            detected = SkillDetector.detect(file_path)
            rules: str = SkillDetector.get_rules(detected)
            # Combine results.
            parts: list[str] = [
                f"File: {file_path}",
                f"Active skills: {', '.join(skills)}",
                f"Has async: {analysis['has_async']}",
                f"Has HTTP: {analysis['has_http']}",
                f"Has database: {analysis['has_database']}",
                f"Has patterns: {analysis['has_patterns']}",
            ]
            if rules:
                parts.append(f"\nRules:\n{rules}")
            text = "\n".join(parts)
            return [TextContent(type="text", text=text)]

        case "validate_file":
            file_path = str(arguments["file_path"])
            text = MCPTools.validate_file(file_path)
            return [TextContent(type="text", text=text)]

        case "validate_batch":
            file_paths = MCPTools._str_list(arguments["file_paths"])
            text = MCPTools.validate_batch(file_paths)
            return [TextContent(type="text", text=text)]

        case "analyze_types":
            file_path = str(arguments["file_path"])
            text = MCPTools.analyze_types(file_path)
            return [TextContent(type="text", text=text)]

        case "generate_docstrings":
            file_path = str(arguments["file_path"])
            text = MCPTools.generate_docstrings(file_path)
            return [TextContent(type="text", text=text)]

        case "check_annotations":
            file_path = str(arguments["file_path"])
            text = MCPTools.check_annotations(file_path)
            return [TextContent(type="text", text=text)]

        case "get_patterns":
            min_count: int = MCPTools._as_int(arguments.get("min_count", 1), 1)
            text = MCPTools.get_patterns(min_count)
            return [TextContent(type="text", text=text)]

        case "run_tests":
            target: str = str(arguments["target"])
            expression: str | None = arguments.get("expression")  # type: ignore[assignment]
            text = await MCPTools.run_tests(target, expression)
            return [TextContent(type="text", text=text)]

        case "security_scan":
            file_path = str(arguments["file_path"])
            text = SecurityScanner.scan(file_path)
            return [TextContent(type="text", text=text)]

        case "complexity_report":
            file_path = str(arguments["file_path"])
            max_complexity: int = MCPTools._as_int(
                arguments.get("max_complexity", 10),
                10,
            )
            text = ComplexityAnalyzer.report(file_path, max_complexity)
            return [TextContent(type="text", text=text)]

        case "scaffold":
            kind: str = str(arguments["kind"])
            scaffold_name: str = str(arguments["name"])
            text = Scaffolder.generate(kind, scaffold_name)
            return [TextContent(type="text", text=text)]

        case "fix_batch":
            file_paths = MCPTools._str_list(arguments["file_paths"])
            text = await MCPTools.fix_batch(file_paths)
            return [TextContent(type="text", text=text)]

        case "summary":
            file_path = str(arguments["file_path"])
            text = await MCPTools.summary(file_path)
            return [TextContent(type="text", text=text)]

        case "outline":
            outline_path: str = str(arguments["path"])
            text = Outline.of(outline_path)
            return [TextContent(type="text", text=text)]

        case "check_stdlib":
            file_path = str(arguments["file_path"])
            text = StdlibFirstChecker.check(file_path)
            return [TextContent(type="text", text=text)]

        case "deps_of":
            file_path = str(arguments["file_path"])
            graph: CodeGraph = _get_graph(file_path)
            deps: list[str] = graph.deps_of(file_path)
            if deps:
                text = f"{file_path} imports:\n" + "\n".join(f"  {d}" for d in deps)
            else:
                text = f"{file_path}: no imports"
            return [TextContent(type="text", text=text)]

        case "dependents_of":
            file_path = str(arguments["file_path"])
            graph = _get_graph(file_path)
            rels: list[str] = graph.dependents_of(file_path)
            if rels:
                lines = [f"{file_path} is imported by:"]
                lines.extend(f"  {r}" for r in rels)
                text = "\n".join(lines)
            else:
                text = f"{file_path}: not imported by anything"
            return [TextContent(type="text", text=text)]

        case "graph_of":
            file_path = str(arguments["file_path"])
            depth: int = MCPTools._as_int(arguments.get("depth", 1), 1)
            graph = _get_graph(file_path)
            subgraph: dict[str, object] = graph.graph_of(file_path, depth)
            text = dumps(subgraph, indent=2, ensure_ascii=False)
            return [TextContent(type="text", text=text)]

        case "exports_of":
            file_path = str(arguments["file_path"])
            graph = _get_graph(file_path)
            exports: list[str] = graph.exports_of(file_path)
            if exports:
                text = f"{file_path} exports:\n" + "\n".join(f"  {e}" for e in exports)
            else:
                text = f"{file_path}: no public exports"
            return [TextContent(type="text", text=text)]

        case "affected_by":
            file_path = str(arguments["file_path"])
            graph = _get_graph(file_path)
            affected: list[str] = graph.affected_by(file_path)
            if affected:
                lines = [f"Changing {file_path} affects:"]
                lines.extend(f"  {a}" for a in affected)
                text = "\n".join(lines)
            else:
                text = f"{file_path}: nothing depends on it"
            return [TextContent(type="text", text=text)]

        case "graph_summary":
            file_path = str(arguments["file_path"])
            graph = _get_graph(file_path)
            text = graph.summary(file_path)
            return [TextContent(type="text", text=text)]

        case "rebuild_graph":
            graph = CodeGraph()
            graph.build()
            graph.save()
            text = f"Graph rebuilt: {len(graph.to_dict())} files indexed"
            return [TextContent(type="text", text=text)]

        case "smart_context":
            file_path = str(arguments["file_path"])
            text = await MCPTools.smart_context(file_path)
            return [TextContent(type="text", text=text)]

        case "smart_context_actions":
            file_path = str(arguments["file_path"])
            text = await MCPTools.smart_context_actions(file_path)
            return [TextContent(type="text", text=text)]

        case "run_and_capture":
            file_path = str(arguments["file_path"])
            text = await to_thread(MCPTools.run_and_capture, file_path)
            return [TextContent(type="text", text=text)]

        case "test_function":
            file_path = str(arguments["file_path"])
            func_name = str(arguments["function_name"])
            args = arguments.get("args")
            kwargs = arguments.get("kwargs")
            if args is not None and not isinstance(args, list):
                raise ValueError("args must be a list")
            if kwargs is not None and not isinstance(kwargs, dict):
                raise ValueError("kwargs must be a mapping")
            text = await to_thread(
                MCPTools.test_function, file_path, func_name, args, kwargs
            )
            return [TextContent(type="text", text=text)]

        case "check_types_runtime":
            file_path = str(arguments["file_path"])
            text = await to_thread(MCPTools.check_types_runtime, file_path)
            return [TextContent(type="text", text=text)]

        case "refactor_suggestions":
            file_path = str(arguments["file_path"])
            tree = parse_ast_cached(file_path)
            suggestions = detect_refactor_opportunities(file_path, tree)
            if not suggestions:
                text = f"{file_path}: no refactoring opportunities found"
            else:
                sorted_s = sorted(suggestions, key=lambda s: -s.confidence)
                lines = [f"{file_path}: {len(sorted_s)} suggestions"]
                for s in sorted_s[:10]:
                    lines.append(f"  {s.to_compact()}")
                text = "\n".join(lines)
            return [TextContent(type="text", text=text)]

        case "optimization_stats":
            ast_stats = ast_cache_stats()
            file_metrics = metrics_summary()
            profiling = profiling_is_enabled()
            lines = [
                "Optimization stats:",
                f"  AST cache: {ast_stats['entries']} entries "
                f"(TTL {ast_stats['max_age_seconds']}s)",
                f"  File metrics: {file_metrics['files']} files, "
                f"{file_metrics.get('total_lines', 0)} lines",
                f"  Stale files: {file_metrics.get('stale_files', 0)}",
                f"  Profiling: {'enabled' if profiling else 'disabled'}",
            ]
            text = "\n".join(lines)
            return [TextContent(type="text", text=text)]

        case "profiling_enable":
            profiling_enable()
            return [
                TextContent(type="text", text="Profiling enabled (tracemalloc started)")
            ]

        case "profiling_disable":
            profiling_disable()
            return [
                TextContent(
                    type="text", text="Profiling disabled (tracemalloc stopped)"
                )
            ]

        case "profiling_snapshot":
            snap = profiling_snapshot()
            if snap is None:
                text = "Profiling not enabled. Call profiling_enable first."
            else:
                text = (
                    f"Memory snapshot:\n"
                    f"  Current: {snap['current_human']}\n"
                    f"  Peak: {snap['peak_human']}"
                )
            return [TextContent(type="text", text=text)]

        case "stale_files":
            max_age = float(str(arguments.get("max_age", 60.0)))
            stale = get_stale_files(max_age)
            if not stale:
                text = f"No files stale (>{max_age}s)"
            else:
                lines = [f"{len(stale)} stale files (>{max_age}s):"]
                for fp in stale[:20]:
                    lines.append(f"  {fp}")
                text = "\n".join(lines)
            return [TextContent(type="text", text=text)]

        case "clear_optimization_caches":
            mcp_count = mcp_cache_clear()
            text = (
                f"Caches cleared:\n"
                f"  MCP cache: {mcp_count} entries removed\n"
                f"  (AST cache expires automatically via TTL)"
            )
            return [TextContent(type="text", text=text)]

        case "auto_refactor":
            file_path = str(arguments["file_path"])
            dry_run = bool(arguments.get("dry_run", True))
            result = CodemodEngine.apply_all(file_path, dry_run=dry_run)
            if result.applied:
                text = f"{result.to_compact()}\n{result.to_diff()}"
            else:
                text = result.to_compact()
            return [TextContent(type="text", text=text)]

        case "dead_code":
            file_path = str(arguments["file_path"])
            text = DeadCodeAnalyzer.analyze(file_path).to_compact()
            return [TextContent(type="text", text=text)]

        case "security_scan_bandit":
            file_path = str(arguments["file_path"])
            text = await to_thread(_bandit_report, file_path)
            return [TextContent(type="text", text=text)]

        case "sort_imports":
            file_path = str(arguments["file_path"])
            dry_run = bool(arguments.get("dry_run", True))
            sorted_imports = ImportSorter.sort(file_path, dry_run=dry_run)
            text = sorted_imports.to_compact()
            if sorted_imports.diff and not dry_run:
                text += f"\n{sorted_imports.diff[:500]}"
            return [TextContent(type="text", text=text)]

        case "format_black":
            file_path = str(arguments["file_path"])
            text = CodeFormatter.format(file_path, dry_run=False).to_compact()
            return [TextContent(type="text", text=text)]

        case "pre_commit_fix":
            file_path = str(arguments["file_path"])
            dry_run = bool(arguments.get("dry_run", True))
            fixes = await to_thread(PreCommitFixer.fix_all, file_path, dry_run=dry_run)
            text = fixes.to_compact()
            if fixes.fixed:
                text += "\n" + fixes.to_diff_summary()
            if fixes.errors:
                text += "\n  errors: " + ", ".join(fixes.errors)
            return [TextContent(type="text", text=text)]

        case "compact_prompt":
            file_path = str(arguments["file_path"])
            ctx = await SmartContextBuilder.build(file_path)
            prompt = PromptBuilder.from_smart_context(ctx)
            text = prompt.to_tokens()
            return [TextContent(type="text", text=text)]

        case "refactor_prompt":
            file_path = str(arguments["file_path"])
            suggestions = detect_refactor_opportunities(file_path)
            refactor = RefactorPromptBuilder.from_suggestions(file_path, suggestions)
            text = refactor.to_tokens()
            return [TextContent(type="text", text=text)]

        case "dead_code_prompt":
            file_path = str(arguments["file_path"])
            dead_code = DeadCodeAnalyzer.analyze(file_path)
            text = DeadCodePromptBuilder.from_result(dead_code).to_tokens()
            return [TextContent(type="text", text=text)]

        case "get_instruction":
            category = str(arguments["category"])
            text = get_instruction(category)
            if not text:
                available = ", ".join(sorted(SKILL_INSTRUCTIONS.keys()))
                text = f"Unknown category. Available: {available}"
            return [TextContent(type="text", text=text)]

        case "generate_code":
            kind = str(arguments["kind"])
            gen_name = str(arguments["name"])
            fields = arguments.get("fields")
            spec: dict[str, object] = {"kind": kind, "name": gen_name}
            if fields:
                spec["fields"] = fields
            generated = CodeGenEngine.from_spec(spec)
            text = f"[{generated.kind}] {generated.name}\n\n{generated.source}"
            return [TextContent(type="text", text=text)]

        case _:
            raise ValueError(f"Unknown tool: {name}")


async def main() -> None:
    """Start MCP server on stdio."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


if __name__ == "__main__":
    run(main())
