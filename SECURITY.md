# Security policy

## Report a vulnerability

[Send a private report through GitHub](https://github.com/venvk/python-pro/security/advisories/new). Keep sensitive details out of public issues, pull requests and discussions.

Include the python-pro version or commit, operating system, Python version and the affected component. Describe what happened, what you expected and who could be affected. If possible, include a minimal example using synthetic data. Remove credentials, private source code and personal information from logs and screenshots.

Use the private advisory thread for follow-up questions and coordination before public disclosure.

## Scope

Reports can cover the CLI, MCP server, desktop bundle, Claude Code plugin, hooks and language server. If you found the problem in an older release, mention whether it also occurs in the [latest release](https://github.com/venvk/python-pro/releases/latest) if you know.

## Local access

python-pro runs with your account's permissions. The `fix` command and the post-edit hook can rewrite files in place. The MCP server also offers tools that run Python code and tests. Use these tools only in workspaces you trust.

The post-edit hook runs the edited script only when `PYTHON_PRO_RUN_ON_EDIT=1`. Set `PYTHON_PRO_UNSAFE_FIXES=1` to enable Ruff's unsafe fixes. Set `PYTHON_PRO_ADD_SLOTS=1` to insert `__slots__` automatically. Both options are off by default.

Runtime profiling uses a child process with a timeout. It runs with your account’s permissions and provides no sandbox.
