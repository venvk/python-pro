#!/usr/bin/env python3
# cli/optimizations.py — All performance optimizations in one module.

from __future__ import annotations

from ast import Module, parse
from collections import OrderedDict, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import wraps
from hashlib import blake2b
from pathlib import Path
from time import monotonic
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
    return blake2b(content.encode(), digest_size=8).hexdigest()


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
            now = monotonic()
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

_AST_CACHE: Final[dict[str, tuple[int, float, Module]]] = {}
_AST_TTL: Final[float] = 30.0


def parse_ast_cached(file_path: str) -> Module | None:
    """Parse AST with mtime-aware cache to skip unchanged files."""
    now = monotonic()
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
        tree = parse(source, filename=file_path)
        if len(_AST_CACHE) >= 128 and file_path not in _AST_CACHE:
            _AST_CACHE.pop(next(iter(_AST_CACHE)), None)
        _AST_CACHE[file_path] = (mtime, now, tree)
        return tree
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None


def batch_parse(file_paths: list[str]) -> dict[str, Module | None]:
    """Parse multiple files, reusing cached ASTs."""
    result: dict[str, Module | None] = {}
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
        from tracemalloc import start

        start()
        _TRACEMALLOC_STARTED = True


def profiling_disable() -> None:
    """Disable profiling mode — stops tracemalloc."""
    global _PROFILING_ENABLED, _TRACEMALLOC_STARTED
    _PROFILING_ENABLED = False
    if _TRACEMALLOC_STARTED:
        from tracemalloc import stop

        stop()
        _TRACEMALLOC_STARTED = False


def profiling_is_enabled() -> bool:
    """Check if profiling is enabled."""
    return _PROFILING_ENABLED


def profiling_snapshot() -> dict[str, object] | None:
    """Take a memory snapshot if profiling is enabled."""
    if not _PROFILING_ENABLED:
        return None
    from tracemalloc import get_traced_memory

    current, peak = get_traced_memory()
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
        return monotonic() - self.last_analyzed


_FILE_METRICS: Final[dict[str, FileMetrics]] = {}


def update_file_metrics(
    file_path: str,
    size_bytes: int,
    line_count: int,
    issue_count: int = 0,
    analysis_hash: str = "",
) -> FileMetrics:
    """Update metrics for a file."""
    now = monotonic()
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
    now = monotonic()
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
    tree: Module | None = None,
) -> list[RefactorSuggestion]:
    """Scan AST for common refactoring patterns."""
    if tree is None:
        tree = parse_ast_cached(file_path)
    return scan_tree(file_path, tree) if tree is not None else []


# =============================================================================
# 9. Context compression — group-by-rule
# =============================================================================


def _grouped(label: str, found: Sequence[tuple[str, int]]) -> str:
    """Render findings as 'rule L3,L9', most frequent rule first."""
    lines: dict[str, list[int]] = defaultdict(list)
    for rule, line in found:
        lines[rule].append(line)
    ordered = sorted(lines.items(), key=lambda item: -len(item[1]))
    groups: str = "; ".join(
        f"{rule} "
        + ",".join(f"L{line}" for line in sorted(set(where))[:8])
        + ("..." if len(set(where)) > 8 else "")
        for rule, where in ordered
    )
    return f"  {label}({len(found)}): {groups}"


def compress_compact_output(
    lint_errors: Sequence[LintError],
    issues: Sequence[ValidationIssue],
    security: Sequence[SecurityFinding],
    complexity: Sequence[FunctionComplexity],
) -> str:
    """Compress output by grouping identical rules, keeping every location."""
    parts: list[str] = []
    if lint_errors:
        parts.append(_grouped("lint", [(e.code, e.line) for e in lint_errors]))
    if issues:
        parts.append(_grouped("rules", [(i.rule, i.line) for i in issues]))
    if security:
        parts.append(_grouped("sec", [(f.rule, f.line) for f in security]))
    if complexity:
        ccs = ", ".join(f"{c.name}({c.score}) L{c.line}" for c in complexity[:3])
        parts.append(f"  cc({len(complexity)}): {ccs}")
    return "\n".join(parts)
