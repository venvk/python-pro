#!/usr/bin/env python3
# cli/optimizations.py — All performance optimizations in one module.

from __future__ import annotations

import ast
import hashlib
import time
from collections import OrderedDict, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import wraps
from pathlib import Path
from typing import TYPE_CHECKING, Final, TypeVar

from cli.refactor_suggestions import RefactorSuggestion as RefactorSuggestion
from cli.refactor_suggestions import scan_tree

if TYPE_CHECKING:
    from cli.metrics import FunctionComplexity
    from cli.models import LintError
    from cli.security import SecurityFinding
    from cli.validator import ValidationIssue

F = TypeVar("F", bound=Callable[..., object])

# =============================================================================
# 1. Delta-incrementality — section-level caching
# =============================================================================

_SECTION_HASHES: Final[dict[str, dict[str, str]]] = {}


@dataclass(slots=True)
class SectionDelta:
    """Delta between two analysis runs — only changed sections."""

    changed: list[str]
    unchanged: list[str]
    added: list[str]
    removed: list[str]

    @property
    def has_changes(self) -> bool:
        return bool(self.changed or self.added or self.removed)

    def to_compact(self) -> str:
        parts: list[str] = []
        if self.changed:
            parts.append(f"changed: {', '.join(self.changed)}")
        if self.added:
            parts.append(f"added: {', '.join(self.added)}")
        if self.removed:
            parts.append(f"removed: {', '.join(self.removed)}")
        return "; ".join(parts) if parts else "no changes"


def _section_hash(file_path: str, section: str, content: str) -> str:
    """Hash a specific section of a file's analysis."""
    return hashlib.blake2b(content.encode(), digest_size=8).hexdigest()


def compute_delta(
    file_path: str,
    sections: dict[str, str],
) -> SectionDelta:
    """Compare current sections with cached hashes, return delta."""
    prev = _SECTION_HASHES.get(file_path, {})
    changed: list[str] = []
    added: list[str] = []
    removed: list[str] = []

    for name, content in sections.items():
        new_hash = _section_hash(file_path, name, content)
        if name in prev:
            if prev[name] != new_hash:
                changed.append(name)
        else:
            added.append(name)
        prev[name] = new_hash

    for name in prev:
        if name not in sections:
            removed.append(name)

    _SECTION_HASHES[file_path] = prev
    return SectionDelta(
        changed=changed,
        unchanged=[n for n in sections if n not in changed and n not in added],
        added=added,
        removed=removed,
    )


# =============================================================================
# 2. MCP call caching — LRU cache by arguments and file metadata with TTL
# =============================================================================

_MCP_CACHE: Final[OrderedDict[str, tuple[float, object]]] = OrderedDict()
_MCP_TTL: Final[float] = 5.0  # seconds
_MCP_MAX: Final[int] = 200


def mcp_cache(ttl: float = _MCP_TTL) -> Callable[[F], F]:
    """Decorator: cache MCP tool results by arguments with TTL + LRU eviction."""

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: object, **kwargs: object) -> object:
            if not kwargs:
                cache_key = f"{func.__name__}:{args}"
            else:
                sorted_kw = tuple(sorted(kwargs.items()))
                cache_key = f"{func.__name__}:{args}:{sorted_kw}"

            file_path = args[0] if args else kwargs.get("file_path")
            if isinstance(file_path, str):
                try:
                    path = Path(file_path).resolve()
                    stat = path.stat()
                except OSError:
                    return func(*args, **kwargs)
                cache_key += (
                    f":{path}:{stat.st_mtime_ns}:{stat.st_ctime_ns}:{stat.st_size}"
                )
            now = time.monotonic()
            if cache_key in _MCP_CACHE:
                cached_time, cached_val = _MCP_CACHE[cache_key]
                if now - cached_time < ttl:
                    _MCP_CACHE.move_to_end(cache_key)
                    return cached_val

            result = func(*args, **kwargs)
            _MCP_CACHE[cache_key] = (now, result)
            _MCP_CACHE.move_to_end(cache_key)

            # LRU eviction: only remove the oldest entry when over limit.
            while len(_MCP_CACHE) > _MCP_MAX:
                _MCP_CACHE.popitem(last=False)

            return result

        return wrapper  # type: ignore[return-value]

    return decorator


def mcp_cache_clear() -> int:
    """Clear MCP cache. Returns count removed."""
    count = len(_MCP_CACHE)
    _MCP_CACHE.clear()
    return count


# =============================================================================
# 3. Batch processing — shared AST parsing with mtime check
# =============================================================================

_AST_CACHE: Final[dict[str, tuple[int, float, ast.Module]]] = {}
_AST_TTL: Final[float] = 30.0


def parse_ast_cached(file_path: str) -> ast.Module | None:
    """Parse AST with mtime-aware cache to skip unchanged files."""
    now = time.monotonic()
    try:
        file_path = str(Path(file_path).resolve())
        mtime = Path(file_path).stat().st_mtime_ns
    except OSError:
        return None

    if file_path in _AST_CACHE:
        cached_mtime, cached_time, tree = _AST_CACHE[file_path]
        # Skip if file hasn't changed and cache is fresh.
        if mtime == cached_mtime and now - cached_time < _AST_TTL:
            return tree

    try:
        source = Path(file_path).read_text(encoding="utf-8")
        tree = ast.parse(source, filename=file_path)
        if len(_AST_CACHE) >= 128 and file_path not in _AST_CACHE:
            _AST_CACHE.pop(next(iter(_AST_CACHE)), None)
        _AST_CACHE[file_path] = (mtime, now, tree)
        return tree
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None


def batch_parse(file_paths: list[str]) -> dict[str, ast.Module | None]:
    """Parse multiple files, reusing cached ASTs."""
    result: dict[str, ast.Module | None] = {}
    for fp in file_paths:
        result[fp] = parse_ast_cached(fp)
    return result


def ast_cache_stats() -> dict[str, int]:
    """Stats for AST cache."""
    return {
        "entries": len(_AST_CACHE),
        "max_age_seconds": int(_AST_TTL),
    }


# =============================================================================
# 5. Optional profiling — tracemalloc only on demand
# =============================================================================

_PROFILING_ENABLED: bool = False
_TRACEMALLOC_STARTED: bool = False


def profiling_enable() -> None:
    """Enable profiling mode — starts tracemalloc."""
    global _PROFILING_ENABLED, _TRACEMALLOC_STARTED
    _PROFILING_ENABLED = True
    if not _TRACEMALLOC_STARTED:
        import tracemalloc

        tracemalloc.start()
        _TRACEMALLOC_STARTED = True


def profiling_disable() -> None:
    """Disable profiling mode — stops tracemalloc."""
    global _PROFILING_ENABLED, _TRACEMALLOC_STARTED
    _PROFILING_ENABLED = False
    if _TRACEMALLOC_STARTED:
        import tracemalloc

        tracemalloc.stop()
        _TRACEMALLOC_STARTED = False


def profiling_is_enabled() -> bool:
    """Check if profiling is enabled."""
    return _PROFILING_ENABLED


def profiling_snapshot() -> dict[str, object] | None:
    """Take a memory snapshot if profiling is enabled."""
    if not _PROFILING_ENABLED:
        return None
    import tracemalloc

    current, peak = tracemalloc.get_traced_memory()
    return {
        "current_bytes": current,
        "peak_bytes": peak,
        "current_human": _format_bytes_fast(current),
        "peak_human": _format_bytes_fast(peak),
    }


def _format_bytes_fast(n: int) -> str:
    """Fast byte formatting without importing profiler."""
    if n < 1024:
        return f"{n}B"
    if n < 1048576:
        return f"{n / 1024:.1f}KB"
    return f"{n / 1048576:.1f}MB"


# =============================================================================
# 7. Real-time metrics — file watcher state
# =============================================================================


@dataclass(slots=True)
class FileMetrics:
    """Real-time metrics for a file."""

    path: str
    last_modified: float
    last_analyzed: float
    size_bytes: int
    line_count: int
    issue_count: int = 0
    analysis_hash: str = ""

    @property
    def staleness(self) -> float:
        """Seconds since last analysis."""
        return time.monotonic() - self.last_analyzed


_FILE_METRICS: Final[dict[str, FileMetrics]] = {}


def update_file_metrics(
    file_path: str,
    size_bytes: int,
    line_count: int,
    issue_count: int = 0,
    analysis_hash: str = "",
) -> FileMetrics:
    """Update metrics for a file."""
    now = time.monotonic()
    metrics = FileMetrics(
        path=file_path,
        last_modified=now,
        last_analyzed=now,
        size_bytes=size_bytes,
        line_count=line_count,
        issue_count=issue_count,
        analysis_hash=analysis_hash,
    )
    _FILE_METRICS[file_path] = metrics
    return metrics


def get_stale_files(max_age: float = 60.0) -> list[str]:
    """Get files that haven't been analyzed recently."""
    now = time.monotonic()
    return [fp for fp, m in _FILE_METRICS.items() if now - m.last_analyzed > max_age]


def metrics_summary() -> dict[str, object]:
    """Summary of all file metrics."""
    if not _FILE_METRICS:
        return {"files": 0}
    total_lines = sum(m.line_count for m in _FILE_METRICS.values())
    total_issues = sum(m.issue_count for m in _FILE_METRICS.values())
    stale = get_stale_files()
    return {
        "files": len(_FILE_METRICS),
        "total_lines": total_lines,
        "total_issues": total_issues,
        "stale_files": len(stale),
    }


def detect_refactor_opportunities(
    file_path: str,
    tree: ast.Module | None = None,
) -> list[RefactorSuggestion]:
    """Scan AST for common refactoring patterns."""
    if tree is None:
        tree = parse_ast_cached(file_path)
    return scan_tree(file_path, tree) if tree is not None else []


# =============================================================================
# 9. Context compression — group-by-rule
# =============================================================================


def compress_compact_output(
    lint_errors: Sequence[LintError],
    issues: Sequence[ValidationIssue],
    security: Sequence[SecurityFinding],
    complexity: Sequence[FunctionComplexity],
) -> str:
    """Compress compact output by grouping identical rules."""

    parts: list[str] = []

    # Group lint errors by code.
    if lint_errors:
        lint_groups: dict[str, int] = defaultdict(int)
        for e in lint_errors:
            code = getattr(e, "code", "unknown")
            lint_groups[code] += 1
        codes = ", ".join(
            f"{code}x{count}" if count > 1 else code
            for code, count in sorted(lint_groups.items(), key=lambda x: -x[1])
        )
        parts.append(f"  lint({len(lint_errors)}): {codes}")

    # Group validation issues by rule.
    if issues:
        rule_groups: dict[str, int] = defaultdict(int)
        for i in issues:
            rule = getattr(i, "rule", "unknown")
            rule_groups[rule] += 1
        rules = ", ".join(
            f"{rule}x{count}" if count > 1 else rule
            for rule, count in sorted(rule_groups.items(), key=lambda x: -x[1])
        )
        parts.append(f"  rules({len(issues)}): {rules}")

    # Group security by rule.
    if security:
        sec_groups: dict[str, int] = defaultdict(int)
        for f in security:
            rule = getattr(f, "rule", "unknown")
            sec_groups[rule] += 1
        secs = ", ".join(
            f"{rule}x{count}" if count > 1 else rule
            for rule, count in sorted(sec_groups.items(), key=lambda x: -x[1])
        )
        parts.append(f"  sec({len(security)}): {secs}")

    # Complexity — just top 3.
    if complexity:
        ccs = ", ".join(f"{c.name}({c.score})" for c in complexity[:3])
        parts.append(f"  cc({len(complexity)}): {ccs}")

    return "\n".join(parts)
