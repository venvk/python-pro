<p align="center">
  <img src="https://raw.githubusercontent.com/wiki/venvk/python-pro/assets/banner.png" alt="python-pro" width="100%">
</p>

<p align="center">
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="ruff.toml"><img src="https://img.shields.io/badge/Ruff-D7FF64?style=flat-square&amp;logo=ruff&amp;logoColor=black" alt="Ruff"></a>
  <a href="mypy.ini"><img src="https://img.shields.io/badge/mypy-2A6DB2?style=flat-square" alt="mypy"></a>
  <a href="cli/linters.py"><img src="https://img.shields.io/badge/Pyright-4054B2?style=flat-square" alt="Pyright"></a>
  <a href="cli/fixer.py"><img src="https://img.shields.io/badge/Black-18181B?style=flat-square" alt="Black"></a>
  <a href="https://github.com/venvk/python-pro/releases/latest"><img src="https://img.shields.io/github/v/release/venvk/python-pro?style=flat-square&amp;logo=github&amp;label=release" alt="Latest release"></a>
  <a href="https://github.com/venvk/python-pro/releases/latest"><img src="https://img.shields.io/github/downloads/venvk/python-pro/latest/total?style=flat-square&amp;logo=github&amp;label=downloads" alt="Downloads"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-26965C?style=flat-square" alt="MIT license"></a>
  <br>
  <a href="https://claude.ai/customize/plugins/id/ed2e35c4-3ec6-44b4-ade2-8c13a9a7959f%40anthropic-plugin-directory?via=directory"><img src="https://img.shields.io/badge/Claude_Directory-Add_Python_Pro_Review-D97757?style=flat-square&amp;logo=claude&amp;logoColor=white" alt="Add Python Pro Review from the Claude Directory"></a>
  <a href="#claude-code"><img src="https://img.shields.io/badge/Claude_Code-Plugin-D97757?style=flat-square&amp;logo=claude&amp;logoColor=white" alt="Claude Code plugin"></a>
  <a href="scripts/run-mcp.sh"><img src="https://img.shields.io/badge/MCP-50_tools-8A2BE2?style=flat-square&amp;logo=modelcontextprotocol&amp;logoColor=white" alt="50 MCP tools"></a>
  <a href="https://registry.modelcontextprotocol.io/?q=io.github.venvk%2Fpython-pro"><img src="https://img.shields.io/badge/Official_MCP_Registry-listed-8A2BE2?style=flat-square&amp;logo=modelcontextprotocol&amp;logoColor=white" alt="Listed in the Official MCP Registry"></a>
  <a href="https://mcpservers.org/servers/venvk/python-pro"><img src="https://mcpservers.org/badge.svg" alt="Listed on mcpservers.org"></a>
  <a href="https://mcprush.com/to/python-pro-mcp?ref=badge"><img src="https://mcprush.com/badge/python-pro-mcp/score.svg" alt="Python Pro MCP on mcprush"></a>
  <a href="scripts/run-lsp.sh"><img src="https://img.shields.io/badge/LSP-server-3178C6?style=flat-square" alt="LSP server"></a>
  <a href="#estimated-token-savings"><img src="https://img.shields.io/badge/Estimated_token_savings-54%E2%80%9368%25-087E71?style=flat-square" alt="Estimated token savings of 54–68%"></a>
</p>

# python-pro

python-pro fixes Python files locally and reports the issues that remain.
Run it from the command line or after Python edits in Claude Code.
The checks and fixes run without a model call.

For a read-only review, add [Python Pro Review from the Claude Directory](https://claude.ai/customize/plugins/id/ed2e35c4-3ec6-44b4-ade2-8c13a9a7959f%40anthropic-plugin-directory?via=directory), which brings the `/review` command and six agents.

[Quick start](#quick-start) · [Token savings](#estimated-token-savings) · [Integrations](#integrations) · [Python rules](skills/python-pro/SKILL.md)

In `example.py`, `fix` removes the unused import and adds a file header.

```diff
-import os
+#!/usr/bin/env python3
+# example.py
+from __future__ import annotations

 total: int = price * 2
```

The command exits with status `1` and points to the undefined variable.

```text
example.py:5:14: F821 Undefined name `price` [ruff]
```

## Quick start

### <img src="assets/clients/claude.png" width="20" height="20" align="center" alt=""> Claude Code

Install the plugin from this repository in one step:

```sh
claude plugin install python-pro --marketplace venvk/python-pro
```

This loads the skill, the `/py-lint` command, the edit hooks, the MCP server and the language server. For the read-only `/review` command with six agents, add [Python Pro Review from the Claude Directory](https://claude.ai/customize/plugins/id/ed2e35c4-3ec6-44b4-ade2-8c13a9a7959f%40anthropic-plugin-directory?via=directory), documented in the [review plugin](python-pro-review/README.md).

To work against a local clone instead, start Claude Code in your project with the path to the checkout. This loads the hooks, MCP tools and language server for that session.

```sh
claude --plugin-dir /absolute/path/to/python-pro
```

### MCP server only

Expand a client to copy its command. If you loaded the full Claude Code plugin, its MCP server is already available.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git first. Commands starting with `npx` also need Node.js. After setup, restart the client and look for `python-pro` in its MCP tools.

[Terminal clients](#terminal-clients) · [Editors and IDEs](#editors-and-ides) · [Desktop](#desktop) · [Other editors](#other-editors)

#### Terminal clients

<details>
<summary><img src="assets/clients/amp.png" width="20" height="20" align="center" alt=""> <strong>Amp</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a amp
```

</details>

<details>
<summary><img src="assets/clients/claude.png" width="20" height="20" align="center" alt=""> <strong>Claude Code</strong></summary>

```sh
claude mcp add --scope user python-pro -- uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro
```

</details>

<details>
<summary><img src="assets/clients/cline.png" width="20" height="20" align="center" alt=""> <strong>Cline CLI</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a cline-cli
```

</details>

<details>
<summary><img src="assets/clients/codex.png" width="20" height="20" align="center" alt=""> <strong>Codex</strong></summary>

```sh
codex mcp add python-pro -- uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro
```

</details>

<details>
<summary><img src="assets/clients/devin.png" width="20" height="20" align="center" alt=""> <strong>Devin CLI</strong></summary>

Devin CLI and Devin Local share this configuration. If Devin already imports your Windsurf settings, check for `python-pro` before adding it again.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a devin
```

</details>

<details>
<summary><img src="assets/clients/factory.png" width="20" height="20" align="center" alt=""> <strong>Factory Droid</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a factory-droid
```

</details>

<details>
<summary><img src="assets/clients/fx.png" width="20" height="20" align="center" alt=""> <strong>fx</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a fx
```

</details>

<details>
<summary><img src="assets/clients/gemini.png" width="20" height="20" align="center" alt=""> <strong>Gemini CLI</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a gemini-cli
```

</details>

<details>
<summary><img src="assets/clients/copilot.png" width="20" height="20" align="center" alt=""> <strong>GitHub Copilot CLI</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a github-copilot-cli
```

</details>

<details>
<summary><img src="assets/clients/goose.png" width="20" height="20" align="center" alt=""> <strong>Goose</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a goose
```

</details>

<details>
<summary><img src="assets/clients/grok.png" width="20" height="20" align="center" alt=""> <strong>Grok Build</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a grok-build
```

</details>

<details>
<summary><img src="assets/clients/hermes.png" width="20" height="20" align="center" alt=""> <strong>Hermes Agent</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a hermes
```

</details>

<details>
<summary><img src="assets/clients/kilo.png" width="20" height="20" align="center" alt=""> <strong>Kilo Code</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a kilo-code
```

</details>

<details>
<summary><img src="assets/clients/kimi.png" width="20" height="20" align="center" alt=""> <strong>Kimi Code</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a kimi-code
```

</details>

<details>
<summary><img src="assets/clients/kiro.png" width="20" height="20" align="center" alt=""> <strong>Kiro CLI</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a kiro-cli
```

</details>

<details>
<summary><img src="assets/clients/mastra.png" width="20" height="20" align="center" alt=""> <strong>Mastra Code</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a mastracode
```

</details>

<details>
<summary><img src="assets/clients/mcporter.png" width="20" height="20" align="center" alt=""> <strong>MCPorter</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a mcporter
```

</details>

<details>
<summary><img src="assets/clients/openclaw.png" width="20" height="20" align="center" alt=""> <strong>OpenClaw</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a openclaw
```

</details>

<details>
<summary><img src="assets/clients/opencode.png" width="20" height="20" align="center" alt=""> <strong>OpenCode</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a opencode
```

</details>

<details>
<summary><img src="assets/clients/pi.png" width="20" height="20" align="center" alt=""> <strong>Pi</strong></summary>

Install `pi-mcp-adapter` with `pi install npm:pi-mcp-adapter` first. Run `/reload` in an active Pi session after setup.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a pi
```

</details>

#### Editors and IDEs

<details>
<summary><img src="assets/clients/antigravity.png" width="20" height="20" align="center" alt=""> <strong>Antigravity</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a antigravity
```

</details>

<details>
<summary><img src="assets/clients/cline.png" width="20" height="20" align="center" alt=""> <strong>Cline extension for VS Code</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a cline
```

</details>

<details>
<summary><img src="assets/clients/cursor.png" width="20" height="20" align="center" alt=""> <strong>Cursor</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a cursor
```

</details>

<details>
<summary><img src="assets/clients/junie.png" width="20" height="20" align="center" alt=""> <strong>Junie for JetBrains and Junie CLI</strong></summary>

Junie CLI and the JetBrains IDE plugin share `~/.junie/mcp/mcp.json` with the default home directory.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a junie
```

</details>

<details>
<summary><img src="assets/clients/vscode.png" width="20" height="20" align="center" alt=""> <strong>VS Code</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a vscode
```

</details>

<details>
<summary><img src="assets/clients/windsurf.png" width="20" height="20" align="center" alt=""> <strong>Windsurf</strong></summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a windsurf
```

</details>

<details>
<summary><img src="assets/clients/zed.png" width="20" height="20" align="center" alt=""> <strong>Zed</strong></summary>

Run this in the project root. It adds `python-pro` to `.zed/settings.json` for that project.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -a zed -y
```

</details>

#### Desktop

<details>
<summary><img src="assets/clients/claude.png" width="20" height="20" align="center" alt=""> <strong>Claude Desktop</strong></summary>

Download [python-pro.mcpb](https://github.com/venvk/python-pro/releases/latest/download/python-pro.mcpb) and open it in Claude Desktop with UV extension support.

Or run this command and restart Claude Desktop.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.1 python-pro" -n python-pro -g -a claude-desktop
```

</details>

#### Other editors

<details>
<summary><img src="assets/clients/mcp.png" width="20" height="20" align="center" alt=""> <strong>Custom stdio configuration</strong></summary>

If your editor supports local MCP servers over stdio, set the name to `python-pro`, the command to `uvx` and the arguments to the following JSON array.

```json
["--from", "git+https://github.com/venvk/python-pro@v0.0.1", "python-pro"]
```

</details>

## Standalone Python CLI

To run the checks yourself on macOS or Linux, use Python 3.11 or newer.

```sh
git clone https://github.com/venvk/python-pro.git
cd python-pro
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
PYTHONPATH=. python -m cli check cli/models.py
```

You should see `cli/models.py: syntax OK`. To lint the file and check types
without editing it, use `lint`.

```sh
PYTHONPATH=. python -m cli lint cli/models.py --linters ruff,mypy --json
```

`fix` **edits the file in place**. Run it from the clone root with the path to your file.
Set `PYTHON_PRO_UNSAFE_FIXES=1` to enable Ruff's unsafe fixes. Set `PYTHON_PRO_ADD_SLOTS=1` to insert `__slots__` automatically. Both options are off by default.

```sh
PYTHONPATH=. python -m cli fix /path/to/example.py
```

Runtime profiling uses a child process with a timeout. It runs with your account’s permissions and provides no sandbox.

MCP batch tools accept up to 500 paths per request. The pipeline processes up to eight files at once per batch.

The [codemods](https://github.com/venvk/python-pro/wiki/Codemods) run before and after Ruff and Black. The final
checks cover [Python rules](skills/python-pro/SKILL.md), security, dependencies
and functions with cyclomatic complexity above 10.

## Estimated token savings

These examples assume the agent would otherwise reread and rewrite the file.
With python-pro, local tools apply routine fixes and the agent gets a short report.

![Estimated tokens per edit without and with python-pro. For 300 lines, 5,500 vs 2,550 (54% saved). For 1,000 lines, 12,000 vs 4,000 (67%). For 3,000 lines, 25,000 vs 8,000 (68%).](assets/token-savings.svg)

These figures are estimates. We haven't measured token usage in paired AI sessions.
Agents that already edit small sections may save less.

<a name="-installation"></a>

## Integrations

| Tool | Setup |
| --- | --- |
| Claude Code | [Choose read-only review or automatic fixes](#claude-code). |
| MCP clients | Set the server command to the absolute path of [`scripts/run-mcp.sh`](scripts/run-mcp.sh). |
| Cursor or Windsurf | Copy [`.cursorrules`](.cursorrules) or [`.windsurfrules`](.windsurfrules) to your project root. |
| GitHub Copilot | Merge [`.github/copilot-instructions.md`](.github/copilot-instructions.md) into the same path in your project. |
| Codex or OpenCode | Add the relevant [Python rules](skills/python-pro/SKILL.md) to your project's `AGENTS.md`. |

Rule files guide the agent. The Claude Code post-edit hook also applies fixes in place.

- `PYTHON_PRO_NO_CACHE=1` rechecks unchanged clean files after a configuration change.
- `PYTHON_PRO_RUN_ON_EDIT=1` lets the post-edit hook execute the edited script. This is off by default.

[Wiki](https://github.com/venvk/python-pro/wiki) · [Installation and Git hooks](https://github.com/venvk/python-pro/wiki/Installation)

## Links

- [Claude Directory](https://claude.ai/customize/plugins/id/ed2e35c4-3ec6-44b4-ade2-8c13a9a7959f%40anthropic-plugin-directory?via=directory): Python Pro Review, the read-only `/review` edition.
- [Official MCP Registry](https://registry.modelcontextprotocol.io/?q=io.github.venvk%2Fpython-pro): `io.github.venvk/python-pro`, the stdio server.
- [Glama](https://glama.ai/mcp/servers/@venvk/python-pro): `python-pro` in the Glama MCP registry.
- [mcpservers.org](https://mcpservers.org/servers/venvk/python-pro): `python-pro` in the Awesome MCP Servers directory.
- [mcprush](https://mcprush.com/venvk/python-pro-mcp): `python-pro` in the mcprush MCP directory, security grade A.
