#!/usr/bin/env bash
# Build the desktop extension from the tracked runtime files.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - <<'PY'
from json import dumps, loads
from pathlib import Path
from subprocess import check_output
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

version = loads(Path('manifest.json').read_text())['version']
dependencies = Path('requirements.txt').read_text().splitlines()
files = check_output(['git', 'ls-files', 'cli', 'skills', 'memory', 'mcp_server'], text=True).splitlines()
with ZipFile('python-pro.mcpb', 'w', compression=ZIP_DEFLATED) as bundle:
    for name in sorted(files + ['LICENSE', 'manifest.json', 'ruff.toml', 'mypy.ini', 'pyrightconfig.json']):
        bundle.writestr(ZipInfo(name), Path(name).read_bytes(), ZIP_DEFLATED)
    bundle.writestr(ZipInfo('launch.py'), Path('mcp_server/__main__.py').read_bytes())
    bundle.writestr(ZipInfo('pyproject.toml'), f'''[project]
name = "python-pro-mcp"
version = "{version}"
requires-python = ">=3.11"
dependencies = {dumps(dependencies)}
''')
PY
