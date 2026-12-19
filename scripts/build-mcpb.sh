#!/usr/bin/env bash
# scripts/build-mcpb.sh — Build the desktop extension and record its hash in server.json.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - <<'PY'
from hashlib import sha256
from json import dumps, loads
from pathlib import Path
from subprocess import check_output
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

version = loads(Path('manifest.json').read_text())['version']
dependencies = Path('requirements.txt').read_text().splitlines()
files = check_output(['git', 'ls-files', '-co', '--exclude-standard', 'cli', 'skills', 'memory', 'mcp_server'], text=True).splitlines()
with ZipFile('python-pro.mcpb', 'w', compression=ZIP_DEFLATED) as bundle:
    for name in sorted(files + ['LICENSE', 'manifest.json', 'ruff.toml', 'mypy.ini', 'pyrightconfig.json']):
        bundle.writestr(ZipInfo(name), Path(name).read_bytes(), ZIP_DEFLATED)
    bundle.writestr(ZipInfo('icon.png'), Path('.claude-plugin/icon.png').read_bytes())
    bundle.writestr(ZipInfo('launch.py'), Path('mcp_server/__main__.py').read_bytes())
    bundle.writestr(ZipInfo('pyproject.toml'), f'''[project]
name = "python-pro-mcp"
version = "{version}"
requires-python = ">=3.11"
dependencies = {dumps(dependencies)}
''')

# The MCP Registry checks this hash against the file attached to the release.
registry = loads(Path('server.json').read_text())
registry['version'] = version
package = registry['packages'][0]
package['identifier'] = f'https://github.com/venvk/python-pro/releases/download/v{version}/python-pro.mcpb'
package['fileSha256'] = sha256(Path('python-pro.mcpb').read_bytes()).hexdigest()
Path('server.json').write_text(dumps(registry, indent=2) + '\n')
PY
