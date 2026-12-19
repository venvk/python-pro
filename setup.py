#!/usr/bin/env python3
# setup.py — Package the stdio server for uvx.
from __future__ import annotations

from json import loads
from pathlib import Path

from setuptools import setup

setup(
    name="python-pro-mcp",
    version=loads(Path(".claude-plugin/plugin.json").read_text())["version"],
    python_requires=">=3.11",
    packages=["cli", "mcp_server", "memory", "skills"],
    package_data={
        "skills": ["*.md", "python-pro/SKILL.md"],
        "cli": ["py.typed", "ruff_defaults.toml"],
    },
    install_requires=Path("requirements.txt").read_text().splitlines(),
    entry_points={"console_scripts": ["python-pro=mcp_server.__main__:start"]},
)
