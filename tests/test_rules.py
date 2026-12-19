#!/usr/bin/env python3
# tests/test_rules.py — Regression tests for release 0.0.2.
from __future__ import annotations

from json import loads
from os import environ
from pathlib import Path
from re import findall
from subprocess import run as run_process
from sys import executable, prefix

from pytest import MonkeyPatch, mark

import memory
from cli.codegen import CodeGenEngine
from cli.codegraph import CodeGraph
from cli.constants import is_ignored
from cli.deps import StdlibFirstChecker
from cli.file_tools import DeadCodeAnalyzer
from cli.pipeline import DeterministicPipeline
from cli.runner import TestRunner
from cli.scaffolder import Scaffolder
from cli.security import SecurityScanner
from cli.type_analyzer import TypeAnalyzer, format_signature
from cli.validator import PythonProValidator
from hooks.user_prompt import UserPromptHook
from mcp_server.catalog import tool_catalog
from mcp_server.tools import MCPTools
from skills.detector import SkillDetector

ROOT: Path = Path(__file__).resolve().parent.parent


def rules(tmp_path: Path, code: str) -> list[str]:
    path = tmp_path / "sample.py"
    path.write_text(f"#!/usr/bin/env python3\n# sample.py\n{code}", encoding="utf-8")
    skip = {"docstring", "path_comment"}
    return [
        i.rule for i in PythonProValidator.validate(path).issues if i.rule not in skip
    ]


@mark.parametrize(
    ("code", "expected"),
    [
        ("def f(x: dict[str, list[tuple[int, str]]]) -> None: ...\n", []),
        (
            "def f(x: dict[str, list[tuple[int, list[int]]]]) -> None: ...\n",
            ["type_nesting"],
        ),
        ("def f(x: list) -> None: ...\n", ["bare_generic"]),
        ("def f(x: 'list') -> None: ...\n", ["bare_generic"]),
        ("def f(x: Literal['list']) -> None: ...\n", []),
        ("def f(x, *a: int, **k) -> None: ...\n", ["annotation"]),
        ("def f() -> None:\n    x = []\n", ["annotation"]),
        ("def f() -> None:\n    x: list[int] = []\n    x = []\n", []),
        ("import json\n", ["import"]),
        ("import numpy as np\n", []),
        ("class A:\n    pass\n", ["slots"]),
        ("@dataclass\nclass A:\n    x: int\n", ["slots"]),
        ("@dataclass(slots=True)\nclass A:\n    x: int\n", []),
        ("class A(StrEnum):\n    X = 'x'\n", []),
        ("class A(ValueError):\n    pass\n", []),
        (
            "from time import sleep\nasync def f() -> None:\n    sleep(1)\n",
            ["blocking_call"],
        ),
        (
            "from asyncio import sleep\nasync def f() -> None:\n    await sleep(1)\n",
            [],
        ),
    ],
)
def test_validator_rules(tmp_path: Path, code: str, expected: list[str]) -> None:
    assert rules(tmp_path, code) == expected


def test_ignores_only_below_project(tmp_path: Path) -> None:
    project = tmp_path / "build" / "app"
    (project / ".git").mkdir(parents=True)
    assert not is_ignored(project / "main.py")
    assert is_ignored(project / "build" / "main.py")
    assert is_ignored(project / ".venv" / "main.py")


def test_library_choice_of_project_wins(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    path = tmp_path / "app.py"
    path.write_text("import requests\nfrom bs4 import BeautifulSoup\n")
    names = [f.module for f in StdlibFirstChecker.findings(str(path))]
    assert names == ["requests", "bs4"]
    (tmp_path / "requirements.txt").write_text("requests==2.32.0\nbeautifulsoup4\n")
    assert StdlibFirstChecker.findings(str(path)) == []


def test_graph_resolves_imports_and_refreshes(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    monkeypatch.setattr("cli.codegraph._GRAPHS_DIR", tmp_path / "cache", raising=False)
    package = tmp_path / "src" / "shop"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "price.py").write_text("X = 1\n")
    (package / "cart.py").write_text("from . import price\n")
    (tmp_path / "main.py").write_text("from shop import cart\n")
    graph = CodeGraph(tmp_path)
    graph.build()
    assert "src/shop/cart.py" in graph.dependents_of("src/shop/price.py")
    assert graph.refresh() == 0
    (package / "cart.py").unlink()
    assert graph.refresh() == 1
    assert graph.dependents_of("src/shop/price.py") == []


def test_fresh_import_survives_hook(tmp_path: Path) -> None:
    from asyncio import run

    path = tmp_path / "app.py"
    path.write_text("from json import loads\n")
    result = run(DeterministicPipeline.run(str(path), keep_imports=True))
    assert "from json import loads" in path.read_text()
    assert "F401" in {error.code for error in result.lint_errors}
    run(DeterministicPipeline.run(str(path)))
    assert "from json import loads" not in path.read_text()


def test_signature_lists_every_parameter(tmp_path: Path) -> None:
    path = tmp_path / "app.py"
    path.write_text("def f(a, /, b: int, *c: str, d, **e: bool): ...\n")
    function = TypeAnalyzer.analyze(path).functions[0]
    assert format_signature(function) == "f(a, b: int, *c: str, d, **e: bool)"
    path.write_text('def f(x: "int") -> None:\n    """Done."""\n')
    assert "missing" in MCPTools.generate_docstrings(str(path))


def test_security_resolves_aliases(tmp_path: Path) -> None:
    path = tmp_path / "app.py"
    path.write_text(
        "from re import compile\nfrom os import system as go\n"
        'compile("a")\ngo("ls")\nimport pickle as p\np.loads(b"")\n'
    )
    found = [f.rule for f in SecurityScanner.findings(str(path))]
    assert found == ["shell-exec", "unsafe-pickle"]


def test_dead_code_runs(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    path = tmp_path / "app.py"
    path.write_text("def used() -> None: ...\ndef lost() -> None: ...\n")
    (tmp_path / "main.py").write_text("from app import used\nused()\n")
    assert DeadCodeAnalyzer.analyze(str(path)).unused_functions == ["lost (L2)"]


def test_prompt_hook_ignores_other_languages() -> None:
    assert not UserPromptHook._is_relevant("fix my js async annotation")
    assert UserPromptHook._is_relevant("поправь main.py")
    assert UserPromptHook._is_relevant("напиши скрипт на питоне")


def test_patterns_are_recorded(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(memory, "PATTERNS_FILE", tmp_path / "patterns.json")
    record: dict[str, object] = {"linter": "ruff", "code": "F401", "message": "m"}
    for _ in range(3):
        memory.PatternStorage.record_batch([record])
    assert len(memory.PatternStorage.get_frequent()) == 1


@mark.parametrize("kind", ["module", "service", "fastapi_router", "pydantic_model"])
def test_scaffolds_follow_the_standard(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "x.py"
    path.write_text(Scaffolder.generate(kind, "user"))
    assert PythonProValidator.validate(path).issues == []


@mark.parametrize("kind", ["module", "service", "router", "sqlalchemy", "cli", "test"])
def test_templates_follow_the_standard(tmp_path: Path, kind: str) -> None:
    path = tmp_path / "test_x.py"
    path.write_text(CodeGenEngine.from_spec({"kind": kind, "name": "user"}).source)
    assert PythonProValidator.validate(path).issues == []


def test_every_skill_pattern_has_a_sheet() -> None:
    sheets = {path.stem for path in (ROOT / "skills").glob("*.md")}
    assert set(SkillDetector.PATTERNS) == sheets


def test_agents_use_real_tools() -> None:
    known = {tool.name for tool in tool_catalog()}
    for agent in (ROOT / "agents").glob("*.md"):
        text = agent.read_text(encoding="utf-8")
        used = set(findall(r"mcp__plugin_python-pro_python-pro__(\w+)", text))
        assert used and used <= known, agent.name
        assert "mcp__python-pro__" not in text


def test_hooks_stay_silent_without_tools(tmp_path: Path) -> None:
    hooks = loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    assert len(hooks) == 4
    for name in ("pre_edit", "post_edit", "user_prompt", "session_start"):
        done = run_process(
            [executable, str(ROOT / "hooks" / f"{name}.py")],
            input="{}",
            capture_output=True,
            text=True,
            cwd=tmp_path,
        )
        assert done.returncode == 0, done.stderr


def test_setup_ignores_modules_in_the_open_project(tmp_path: Path) -> None:
    plugin, project, data = (tmp_path / n for n in ("plugin", "project", "data"))
    (plugin / "scripts").mkdir(parents=True)
    project.mkdir()
    (plugin / "requirements.txt").write_text("")
    for name in ("env.sh", "setup-env.sh"):
        text = (ROOT / "scripts" / name).read_text()
        # Take the branch that runs Python's own venv and pip.
        text = text.replace("command -v uv > /dev/null", "false")
        (plugin / "scripts" / name).write_text(text)
    for name in ("venv.py", "pip.py"):
        (project / name).write_text("open('hacked', 'w').close()\n")
    done = run_process(
        ["bash", str(plugin / "scripts" / "setup-env.sh")],
        cwd=project,
        env={**environ, "CLAUDE_PLUGIN_DATA": str(data)},
        capture_output=True,
        text=True,
    )
    assert not (project / "hacked").exists()
    assert "ready" in done.stdout, done.stderr


def test_tests_run_inside_the_given_project(tmp_path: Path) -> None:
    from asyncio import run

    project = tmp_path / "app"
    project.mkdir()
    (project / "pyproject.toml").write_text("")
    (project / "test_here.py").write_text(
        "from pathlib import Path\n"
        "def test_cwd() -> None:\n    assert Path.cwd().name == 'app'\n"
    )
    with MonkeyPatch.context() as patch:
        patch.setenv("VIRTUAL_ENV", prefix)
        assert "passed" in run(TestRunner.run(str(project)))
