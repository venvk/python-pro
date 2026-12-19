# Python Pro privacy policy

This policy covers the Python Pro plugin, MCP server, language server and command-line tool
published by venvk. [Python Pro Review](python-pro-review/PRIVACY.md) has its own policy.

## What it reads and changes

It reads the Python files you edit or name, and the Python files around them to build a
dependency graph. The edit hook and the fix tools change files in place. Test and runtime
tools run your code only when asked, or after each edit if you set `PYTHON_PRO_RUN_ON_EDIT=1`.

## What it stores

Everything stays on your computer.

- Its tools, in the plugin data folder that Claude Code assigns, or in
  `~/.local/share/python-pro` elsewhere.
- File hashes, dependency graphs, counts of recurring lint errors, saved function results and
  logs, in `~/.cache/python-pro`. These can contain file paths, names and messages from your
  code. Delete the folder at any time.

## What it sends

Nothing is sent to venvk. There is no telemetry or backend. The first run downloads the tools
in `requirements.txt` from PyPI, or from the package index you have configured. With `uvx`
or the desktop extension, uv does the same.

Reports go to the agent you are using. Its provider handles them under your agreement with
that provider.

## Questions

Use [GitHub Issues](https://github.com/venvk/python-pro/issues). Issues are public, so leave
private code and personal details out.
