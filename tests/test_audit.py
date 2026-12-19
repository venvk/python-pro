#!/usr/bin/env python3
# tests/test_audit.py — Regression cases for plugin behavior.
from __future__ import annotations

from asyncio import run, sleep
from os import getpid
from pathlib import Path

from pytest import MonkeyPatch, raises

from cli.cache import SemanticCache
from cli.codegraph import CodeGraph
from cli.codemods import Codemods
from cli.fixer import CodeFixer, FixOutcome
from cli.models import Severity
from cli.parser import LinterParser
from cli.pipeline import DeterministicPipeline, PipelineResult
from cli.pre_commit import PreCommitFixer
from cli.runtime import RuntimeExecutor
from mcp_server.server import call_tool
from mcp_server.tools import MCPTools


def test_multiline(tmp_path: Path) -> None:
    p = tmp_path / "a.py"
    p.write_text(
        "class A:\n    def __init__(\n"
        "        self, x=(1, 2)\n    ): self.x = x  # note\n"
    )
    Codemods.apply(p)
    compile(p.read_text(), str(p), "exec")
    assert ") -> None: self.x = x  # note" in p.read_text()


def test_slots(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    p = tmp_path / "a.py"
    for body in [
        "    def later(self): self.y = 2",
        "    @cached_property\n    def size(self): return 1",
    ]:
        p.write_text("class A:\n    def __init__(self): self.x = 1\n" + body + "\n")
        monkeypatch.setenv("PYTHON_PRO_ADD_SLOTS", "1")
        Codemods.apply(p)
        assert "__slots__" not in p.read_text()


def test_safe_default(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.delenv("PYTHON_PRO_UNSAFE_FIXES", raising=False)
    assert "--unsafe-fixes" not in CodeFixer._ruff_cmd()


def test_preview(tmp_path: Path) -> None:
    p = tmp_path / "a.py"
    original = b"import sys\nx=1\n"
    p.write_bytes(original)
    result = PreCommitFixer.fix_all(str(p))
    assert p.read_bytes() == original
    assert result.fixed
    actual = PreCommitFixer.fix_all(str(p), False)
    assert actual.fixed_size == result.fixed_size == p.stat().st_size
    assert not PreCommitFixer.fix_format(str(p)).fixed


def test_peak(tmp_path: Path) -> None:
    p = tmp_path / "a.py"
    p.write_text("data = [0] * 10000\n")
    assert RuntimeExecutor.execute_file(str(p)).memory_peak_bytes >= 80000


def test_child() -> None:
    result = RuntimeExecutor.execute_function(
        "from os import getpid\ndef pid(): return getpid()", "pid"
    )
    assert result["success"] and result["result"] != str(getpid())


def test_fresh(tmp_path: Path) -> None:
    p = tmp_path / "a.py"
    p.write_text("x=1")
    assert "syntax OK" in MCPTools.check_syntax(str(p))
    p.write_text("x=)")
    assert "syntax OK" not in MCPTools.check_syntax(str(p))


def test_summary(tmp_path: Path) -> None:
    p = tmp_path / "a.py"
    source = "def bad(x=[]): pass\n"
    p.write_text(source)
    assert "clean" not in run(MCPTools.summary(str(p)))
    assert p.read_text() == source


def test_severity() -> None:
    assert (
        LinterParser.parse_ruff("f.py:2:1: F821 undefined", "f.py")[0].severity
        == Severity.ERROR
    )


def test_unknown() -> None:
    with raises(ValueError):
        run(call_tool("missing", {}))


def test_cache_policy(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    path = str(tmp_path / "a.py")
    monkeypatch.setenv("PYTHON_PRO_UNSAFE_FIXES", "0")
    SemanticCache.mark_clean(path, "abc")
    monkeypatch.setenv("PYTHON_PRO_UNSAFE_FIXES", "1")
    assert not SemanticCache.is_clean(path, "abc")


def test_bounded_batch(monkeypatch: MonkeyPatch) -> None:
    active = peak = 0

    async def check(path: str, lint: list[str] | None = None) -> PipelineResult:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await sleep(0)
        active -= 1
        return PipelineResult(file=path, outcome=FixOutcome())

    monkeypatch.setattr(DeterministicPipeline, "run", check)
    run(MCPTools.fix_batch([str(i) for i in range(30)]))
    assert 1 < peak <= 8


def test_graph_body_only(tmp_path: Path) -> None:
    path = tmp_path / "sample.py"
    path.write_text("def f(): return 1\n")
    graph = CodeGraph(tmp_path)
    graph.build()
    path.write_text("def f(): return 2\n")
    assert not graph.update_file(str(path), structure_only=True)
    path.write_text("def g(): return 2\n")
    assert graph.update_file(str(path), structure_only=True)
    assert graph.exports_of(str(path)) == ["g"]
