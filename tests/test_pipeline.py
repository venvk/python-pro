#!/usr/bin/env python3
# tests/test_pipeline.py — End-to-end diagnostics and cache boundaries.

from __future__ import annotations

from asyncio import run
from os import environ
from pathlib import Path
from sys import getsizeof
from unittest.mock import patch

from cli.codegraph import CodeGraph
from cli.constants import project_root
from cli.linters import run_linters
from cli.pipeline import DeterministicPipeline
from cli.profiler import deep_weight
from cli.smart_context import SmartContextBuilder
from hooks.post_edit import PostEditHook


def test_project_boundary(tmp_path: Path) -> None:
    nested = tmp_path / "src" / "pkg"
    nested.mkdir(parents=True)
    assert project_root(nested / "file.py") == nested.resolve()
    (tmp_path / ".git").mkdir()
    assert project_root(nested / "file.py") == tmp_path.resolve()
    assert project_root(tmp_path / "file.py") == tmp_path.resolve()


def test_broken_syntax_is_residue(tmp_path: Path) -> None:
    path = tmp_path / "broken.py"
    path.write_text("def broken(:\n")
    result = run(DeterministicPipeline.run(str(path)))
    assert any(issue.rule == "syntax" for issue in result.issues)
    assert path.read_text() == "def broken(:\n"


def test_ruff_location_and_failed_tools(tmp_path: Path) -> None:
    path = tmp_path / "missing.py"
    path.write_text("value = missing_name\n")
    ruff, unknown = run(run_linters(str(path), ["ruff", "typo"]))
    assert any(e.code == "F821" and e.line == 1 for e in ruff.errors)
    assert not unknown.success and unknown.errors
    with patch.dict(environ, PATH=str(tmp_path)):
        (missing,) = run(run_linters(str(path), ["ruff"]))
    assert not missing.success and missing.errors


def test_fast_lint_cannot_skip_fix(tmp_path: Path) -> None:
    path = tmp_path / "sample.py"
    path.write_text("x = 1\n")
    assert run(DeterministicPipeline.run_fast(str(path))).residual_count == 0
    assert run(DeterministicPipeline.run(str(path))).outcome.changed
    assert path.read_text().startswith("#!")


def test_repeated_context_preserves_diagnostics(tmp_path: Path) -> None:
    path = tmp_path / "dirty.py"
    path.write_text("value: int = missing_name\n")
    for _ in range(3):
        ctx = run(SmartContextBuilder.build(str(path)))
        assert not ctx.clean
        assert any(e.code == "F821" for e in ctx.lint_errors)


def test_graph_keeps_both_directions_after_update(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("import middle\n")
    middle = tmp_path / "middle.py"
    middle.write_text("import lib\n")
    (tmp_path / "lib.py").write_text("import sys\n")
    graph = CodeGraph(tmp_path)
    graph.build()
    middle.write_text("import lib\nvalue = 1\n")
    assert graph.update_file(str(middle))
    view = graph.graph_of("middle.py", depth=2)
    assert view["dependents"] == [{"file": "app.py", "depth": 1}]
    assert view["deps"] == [{"file": "lib", "depth": 1}, {"file": "sys", "depth": 2}]


def test_deep_weight_counts_shared_references_once() -> None:
    child: list[object] = []
    items = [child, child]
    child.append(items)
    assert deep_weight(items) == getsizeof(items) + getsizeof(child)


def test_cache_tracks_fixed_source_and_explicit_checks(tmp_path: Path) -> None:
    path = tmp_path / "sample.py"
    path.write_text("value: int = 1\n")
    first = run(DeterministicPipeline.run(str(path)))
    assert first.outcome.changed and not first.residual_count
    assert run(DeterministicPipeline.run(str(path))).cache_hit
    assert run(PostEditHook._inspect(path)) == ""
    assert run(DeterministicPipeline.run(str(path), ["typo"])).lint_errors
    path.write_text(path.read_text().split("\n", 1)[1])
    assert run(DeterministicPipeline.run(str(path))).outcome.changed
