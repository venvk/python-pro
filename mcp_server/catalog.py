#!/usr/bin/env python3
# mcp_server/catalog.py
from __future__ import annotations

from mcp.types import Tool

from mcp_server.analysis_catalog import analysis_tools


def tool_catalog() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="lint_and_fix",
            description=(
                "Run linters + auto-fix (codemods + ruff + black) in one call."
                " Returns lint report + residue. Best single tool for file analysis."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "linters": {
                        "oneOf": [
                            {"type": "string"},
                            {"type": "array", "items": {"type": "string"}},
                        ],
                        "description": "Specific linters (default: all)",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="lint_file",
            description="Run all linters on a Python file.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "linters": {
                        "oneOf": [
                            {"type": "string"},
                            {"type": "array", "items": {"type": "string"}},
                        ],
                        "description": "Specific linters",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="fix_file",
            description=(
                "Deterministic auto-fix (codemods + ruff --fix"
                " + black), then return ONLY the residue that needs judgment."
                " Run BEFORE hand-editing to save tokens."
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
            name="check_syntax",
            description="Quick syntax check.",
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
            name="lint_batch",
            description="Lint multiple files at once.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "maxItems": 500,
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of file paths",
                    },
                },
                "required": ["file_paths"],
            },
        ),
        Tool(
            name="get_skills",
            description="Detect skills + get rules for a file in one call.",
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
            name="validate_file",
            description="Validate file against python-pro rules.",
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
            name="validate_batch",
            description="Validate multiple files against python-pro rules.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "maxItems": 500,
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of file paths",
                    },
                },
                "required": ["file_paths"],
            },
        ),
        Tool(
            name="analyze_types",
            description="Analyze types in a Python file.",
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
            name="generate_docstrings",
            description="Generate docstrings with type info for a file.",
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
            name="check_annotations",
            description="Report variables missing type annotations (no writes).",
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
            name="get_patterns",
            description="List frequent linter error patterns learned over time.",
            inputSchema={
                "type": "object",
                "properties": {
                    "min_count": {
                        "type": "integer",
                        "description": "Minimum occurrences to include",
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="run_tests",
            description=(
                "Run pytest for a directory or discover tests for a source file."
                " Optional -k expression for filtering."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "File or directory to test",
                    },
                    "expression": {
                        "type": "string",
                        "description": "Optional -k expression",
                    },
                },
                "required": ["target"],
            },
        ),
        Tool(
            name="security_scan",
            description="Scan a file's AST for insecure patterns.",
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
            name="complexity_report",
            description="Report cyclomatic complexity per function.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file",
                    },
                    "max_complexity": {
                        "type": "integer",
                        "description": "Threshold to flag (default 10)",
                    },
                },
                "required": ["file_path"],
            },
        ),
        Tool(
            name="scaffold",
            description=(
                "Generate a conformant skeleton: module / service / "
                "fastapi_router / sqlalchemy_model / pydantic_model / pytest."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "description": (
                            "module|service|fastapi_router|"
                            "sqlalchemy_model|pydantic_model|pytest"
                        ),
                    },
                    "name": {
                        "type": "string",
                        "description": "Name for the generated artefact",
                    },
                },
                "required": ["kind", "name"],
            },
        ),
        Tool(
            name="fix_batch",
            description=(
                "Deterministic auto-fix of many files in parallel; returns only the "
                "per-file residue left after code-only fixes."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "maxItems": 500,
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of file paths",
                    },
                },
                "required": ["file_paths"],
            },
        ),
        Tool(
            name="summary",
            description=("Ultra-compact one-line status for a file (token-saver)."),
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
            name="outline",
            description=(
                "Compact signature-only map of a file or directory "
                "(token-saver; read structure without full files)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "File or directory to outline",
                    },
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="check_stdlib",
            description=(
                "Flag third-party imports replaceable by stdlib or by a "
                "safer/faster async library."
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
        *analysis_tools(),
    ]
