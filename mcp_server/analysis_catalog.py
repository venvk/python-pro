#!/usr/bin/env python3
# mcp_server/analysis_catalog.py
from __future__ import annotations

from mcp.types import Tool


def analysis_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="deps_of",
            description=("Files that file_path imports (outgoing dependencies)."),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="dependents_of",
            description=("Files that import file_path (incoming dependencies)."),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="graph_of",
            description=(
                "Dependency subgraph around a file (deps + dependents, depth-limited)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "depth": {
                        "type": "integer",
                        "description": "Traversal depth (default 1)",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="exports_of",
            description=(
                "Public names (classes, functions, constants) exported by a file."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="affected_by",
            description=("All files transitively affected if file_path changes."),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="graph_summary",
            description=("Ultra-compact one-line dependency summary for a file."),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="rebuild_graph",
            description=("Force rebuild of the dependency graph cache."),
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="smart_context",
            description=(
                "Run ALL checks (lint, validate, security, complexity, graph,"
                " skills) and return ultra-compact context. Zero context waste."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="smart_context_actions",
            description=(
                "Run ALL checks and return compact context + suggested actions."
                " Tells the AI exactly what to fix and what files are affected."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="run_and_capture",
            description=(
                "Execute a Python file and capture all runtime errors with"
                " line numbers, variable values, and conditions."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="test_function",
            description=(
                "Execute a specific function with test arguments and"
                " return result or error with full context."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "function_name": {
                        "type": "string",
                        "description": "Function to call",
                    },
                    "args": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Positional args (JSON strings)",
                    },
                    "kwargs": {
                        "type": "object",
                        "description": "Keyword args (JSON values)",
                    },
                },
                "required": ["file_path", "function_name"],
            },
        ),
        Tool(
            name="check_types_runtime",
            description=(
                "Run file and capture only type-related runtime errors"
                " (TypeError, AttributeError, NameError)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="refactor_suggestions",
            description=(
                "Auto-detect refactoring opportunities: if or isinstance to match,"
                " mutable defaults, try/except/pass to suppress, string concat in loop."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="optimization_stats",
            description=(
                "Show optimization stats: AST cache, MCP cache, file metrics,"
                " lazy imports, profiling state."
            ),
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="profiling_enable",
            description="Enable memory profiling (starts tracemalloc).",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="profiling_disable",
            description="Disable memory profiling (stops tracemalloc).",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="profiling_snapshot",
            description="Take a memory snapshot if profiling is enabled.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="stale_files",
            description="List files that haven't been analyzed recently.",
            inputSchema={
                "type": "object",
                "properties": {
                    "max_age": {
                        "type": "number",
                        "description": "Max age in seconds (default 60)",
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="clear_optimization_caches",
            description="Clear all optimization caches (AST, MCP, metrics).",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="auto_refactor",
            description=(
                "Auto-refactor: apply codemods (remove unused imports, sort imports,"
                " add future annotations, add slots, replace bare except,"
                " modernize syntax). Returns diff."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "dry_run": {
                        "type": "boolean",
                        "description": "Preview changes without writing (default true)",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="dead_code",
            description=(
                "Find dead code: unused imports, functions, classes, variables"
                " using vulture + AST analysis."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="security_scan_bandit",
            description="Compatibility alias for the built-in AST check.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="sort_imports",
            description="Sort imports using isort.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "dry_run": {
                        "type": "boolean",
                        "description": "Preview without writing (default true)",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="format_black",
            description="Format code with black.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="pre_commit_fix",
            description=(
                "Run ALL auto-fixers (autoflake, isort, ruff, black, pyupgrade)"
                " BEFORE AI edits. Maximum token savings."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "dry_run": {
                        "type": "boolean",
                        "description": "Preview changes without writing (default true)",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="compact_prompt",
            description=(
                "Generate ultra-compact AI prompt from analysis results."
                " 80% fewer tokens."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="refactor_prompt",
            description="Generate compact refactor prompt from suggestions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="dead_code_prompt",
            description="Generate compact dead code prompt.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="get_instruction",
            description="Get compact instruction for a skill category.",
            inputSchema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Skill category, e.g. async or typing",
                    },
                },
                "required": ["category"],
            },
        ),
        Tool(
            name="generate_code",
            description=(
                "Generate Python code from template: module, dataclass, pydantic,"
                " service, test, router, sqlalchemy, cli."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "description": (
                            "module|dataclass|pydantic|service|test|router|sqlalchemy|cli"
                        ),
                    },
                    "name": {
                        "type": "string",
                        "description": "Name for generated code",
                    },
                    "fields": {
                        "type": "object",
                        "description": "Field definitions (name: type)",
                    },
                },
                "required": ["kind", "name"],
            },
        ),
    ]
