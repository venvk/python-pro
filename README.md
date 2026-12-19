<p align="center">
  <img src="https://raw.githubusercontent.com/wiki/venvk/python-pro/assets/banner.png" alt="Python Pro mascot: the Python logo as a bodybuilder lifting a dumbbell labelled strict types" width="100%">
</p>

<h1 align="center">Python Pro</h1>

<p align="center">
  <strong>Senior-level Python from your coding agent, checked on every edit.</strong><br>
  Strict types, SOLID design, safe concurrency and lean dependencies. It runs on your machine, without a model call.
</p>

<p align="center">
  <a href="https://github.com/venvk/python-pro/releases/latest"><img src="https://img.shields.io/github/v/release/venvk/python-pro?style=flat-square&amp;logo=github&amp;label=release" alt="Latest release"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="#claude-code"><img src="https://img.shields.io/badge/Claude_Code-plugin-D97757?style=flat-square&amp;logo=claude&amp;logoColor=white" alt="Claude Code plugin"></a>
  <a href="#any-mcp-client"><img src="https://img.shields.io/badge/MCP-50_tools-8A2BE2?style=flat-square&amp;logo=modelcontextprotocol&amp;logoColor=white" alt="50 MCP tools"></a>
  <a href="#what-is-inside"><img src="https://img.shields.io/badge/LSP-server-3178C6?style=flat-square" alt="LSP server"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-26965C?style=flat-square" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://claude.ai/customize/plugins/id/ed2e35c4-3ec6-44b4-ade2-8c13a9a7959f%40anthropic-plugin-directory?via=directory"><img src="https://img.shields.io/badge/Claude_Directory-Python_Pro_Review-D97757?style=flat-square&amp;logo=claude&amp;logoColor=white" alt="Python Pro Review in the Claude Directory"></a>
  <a href="https://registry.modelcontextprotocol.io/?q=io.github.venvk%2Fpython-pro"><img src="https://img.shields.io/badge/Official_MCP_Registry-listed-8A2BE2?style=flat-square&amp;logo=modelcontextprotocol&amp;logoColor=white" alt="Listed in the Official MCP Registry"></a>
  <a href="https://glama.ai/mcp/servers/@venvk/python-pro"><img src="https://glama.ai/mcp/servers/venvk/python-pro/badges/score.svg" alt="Python Pro rating on Glama"></a>
  <a href="https://mcpservers.org/servers/venvk/python-pro"><img src="https://mcpservers.org/badge.svg" alt="Listed on mcpservers.org"></a>
  <a href="https://mcprush.com/to/python-pro-mcp?ref=badge"><img src="https://mcprush.com/badge/python-pro-mcp/score.svg" alt="Python Pro security grade on mcprush"></a>
</p>

<p align="center">
  <a href="#install"><img src="https://img.shields.io/endpoint?style=flat-square&amp;url=https%3A%2F%2Fraw.githubusercontent.com%2Fvenvk%2Fpython-pro%2Fmain%2F.github%2Fbadges%2Fclones.json" alt="Git clones, including plugin and uvx installs"></a>
  <a href="https://github.com/venvk/python-pro/releases/latest"><img src="https://img.shields.io/github/downloads/venvk/python-pro/total?style=flat-square&amp;logo=github&amp;label=desktop%20extension%20downloads" alt="Downloads of the desktop extension"></a>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#what-it-enforces">What it enforces</a> ·
  <a href="#what-is-inside">What is inside</a> ·
  <a href="#settings">Settings</a> ·
  <a href="https://github.com/venvk/python-pro/wiki">Wiki</a>
</p>

## See it work

Ask an agent for a shopping cart and you often get the red lines. With Python Pro you end up with the green ones:

```diff
+#!/usr/bin/env python3
+# cart.py
+from __future__ import annotations
+
-import requests
-from typing import Optional
+from dataclasses import dataclass, field
+
+from httpx import AsyncClient
+

+@dataclass(slots=True)
 class Cart:
-    def __init__(self, items=[]):
-        self.items = items
+    """Items a customer is about to buy."""
+
+    items: list[str] = field(default_factory=list)

-    async def load(self, url: str) -> Optional[dict]:
-        return requests.get(url).json()
+    async def load(self, client: AsyncClient, url: str) -> dict[str, str] | None:
+        """Return the saved cart, or None if there is none."""
+        response = await client.get(url)
+        return response.json() if response.is_success else None
```

| In the first version | What goes wrong | Who fixes it |
| --- | --- | --- |
| `items=[]` | Every cart shares one list, so customers see each other's items. | Agent |
| `requests.get()` in `async def` | The whole program freezes until the server answers. | Agent |
| `.json()` on any response | An error page is treated as a cart. | Agent |
| `dict`, untyped `items` | Nobody, including the type checker, knows what is inside. | Agent |
| No `__slots__` | Objects take more memory, and a mistyped attribute goes unnoticed. | Agent |
| `Optional[dict]`, header, import order, formatting | Outdated or inconsistent style. | Plugin, on its own |

The plugin fixes the mechanical part itself. For the rest it hands the agent a short list with line numbers:

```text
  lint(2): B006 L9; ASYNC210 L13
  rules(8): docstring L8,L12; slots L8; annotation L9; bare_generic L12; blocking_call L13; import L5; mutable_default L9
  dep: requests L5 (consider httpx (async, typed), or socket / asyncio streams for a raw protocol)
```

The last line is only advice. If you asked for `requests`, the agent keeps it and moves the call to a thread.
Once the file is clean, the plugin says nothing.

## Install

### Claude Code

```sh
claude plugin install python-pro --marketplace venvk/python-pro
```

Restart Claude Code. On the first start the plugin installs its pinned tools into its own folder in the
background. Checks begin when that finishes. You need [uv](https://docs.astral.sh/uv/getting-started/installation/)
or Python 3.11+ on macOS or Linux. On Windows, use WSL or the MCP server below.

Only want a reviewer? Add [Python Pro Review](https://claude.ai/customize/plugins/id/ed2e35c4-3ec6-44b4-ade2-8c13a9a7959f%40anthropic-plugin-directory?via=directory) from the Claude Directory. It has a read-only review
command and six agents, and [runs no code](python-pro-review/README.md).

### Any MCP client

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), Git and Node.js, then run:

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g
```

It finds the clients on your computer and lists them. Keep the ones you want selected and confirm. Leave out
Claude Code if you use the plugin, and Zed, which has its own command below. Then restart the client and look for
`python-pro` in its tools.

To set up just one client, open it below and copy its command.

<details>
<summary><strong>Editors and IDEs</strong>: Cursor, VS Code, Windsurf, Zed, JetBrains and more</summary>

<details>
<summary><img src="assets/clients/antigravity.png" width="18" height="18" align="center" alt=""> Antigravity</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a antigravity
```

</details>
<details>
<summary><img src="assets/clients/cline.png" width="18" height="18" align="center" alt=""> Cline extension for VS Code</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a cline
```

</details>
<details>
<summary><img src="assets/clients/cursor.png" width="18" height="18" align="center" alt=""> Cursor</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a cursor
```

</details>
<details>
<summary><img src="assets/clients/junie.png" width="18" height="18" align="center" alt=""> Junie for JetBrains and Junie CLI</summary>

Uses `~/.junie/mcp/mcp.json`.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a junie
```

</details>
<details>
<summary><img src="assets/clients/vscode.png" width="18" height="18" align="center" alt=""> VS Code</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a vscode
```

</details>
<details>
<summary><img src="assets/clients/windsurf.png" width="18" height="18" align="center" alt=""> Windsurf</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a windsurf
```

</details>
<details>
<summary><img src="assets/clients/zed.png" width="18" height="18" align="center" alt=""> Zed</summary>

Run it in the root of the project where you want the checks.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -y -a zed
```

</details>


</details>

<details>
<summary><strong>Terminal agents</strong>: Codex, Gemini CLI, Copilot CLI, OpenCode, Goose and more</summary>

<details>
<summary><img src="assets/clients/codex.png" width="18" height="18" align="center" alt=""> Codex</summary>

```sh
codex mcp add python-pro -- uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro
```

</details>
<details>
<summary><img src="assets/clients/amp.png" width="18" height="18" align="center" alt=""> Amp</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a amp
```

</details>
<details>
<summary><img src="assets/clients/cline.png" width="18" height="18" align="center" alt=""> Cline CLI</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a cline-cli
```

</details>
<details>
<summary><img src="assets/clients/devin.png" width="18" height="18" align="center" alt=""> Devin CLI</summary>

Shared with Devin Local. Skip it if Devin already imports your Windsurf settings.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a devin
```

</details>
<details>
<summary><img src="assets/clients/factory.png" width="18" height="18" align="center" alt=""> Factory Droid</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a factory-droid
```

</details>
<details>
<summary><img src="assets/clients/fx.png" width="18" height="18" align="center" alt=""> fx</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a fx
```

</details>
<details>
<summary><img src="assets/clients/gemini.png" width="18" height="18" align="center" alt=""> Gemini CLI</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a gemini-cli
```

</details>
<details>
<summary><img src="assets/clients/copilot.png" width="18" height="18" align="center" alt=""> GitHub Copilot CLI</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a github-copilot-cli
```

</details>
<details>
<summary><img src="assets/clients/goose.png" width="18" height="18" align="center" alt=""> Goose</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a goose
```

</details>
<details>
<summary><img src="assets/clients/grok.png" width="18" height="18" align="center" alt=""> Grok Build</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a grok-build
```

</details>
<details>
<summary><img src="assets/clients/hermes.png" width="18" height="18" align="center" alt=""> Hermes Agent</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a hermes
```

</details>
<details>
<summary><img src="assets/clients/kilo.png" width="18" height="18" align="center" alt=""> Kilo Code</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a kilo-code
```

</details>
<details>
<summary><img src="assets/clients/kimi.png" width="18" height="18" align="center" alt=""> Kimi Code</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a kimi-code
```

</details>
<details>
<summary><img src="assets/clients/kiro.png" width="18" height="18" align="center" alt=""> Kiro CLI</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a kiro-cli
```

</details>
<details>
<summary><img src="assets/clients/mastra.png" width="18" height="18" align="center" alt=""> Mastra Code</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a mastracode
```

</details>
<details>
<summary><img src="assets/clients/mcporter.png" width="18" height="18" align="center" alt=""> MCPorter</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a mcporter
```

</details>
<details>
<summary><img src="assets/clients/openclaw.png" width="18" height="18" align="center" alt=""> OpenClaw</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a openclaw
```

</details>
<details>
<summary><img src="assets/clients/opencode.png" width="18" height="18" align="center" alt=""> OpenCode</summary>

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a opencode
```

</details>
<details>
<summary><img src="assets/clients/pi.png" width="18" height="18" align="center" alt=""> Pi</summary>

Run `pi install npm:pi-mcp-adapter` first, then this command, then `/reload`.

```sh
npx -y add-mcp@2.8.0 "uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro" -n python-pro -g -y -a pi
```

</details>


</details>

<details>
<summary><strong>Claude Desktop</strong></summary>

Open [python-pro.mcpb](https://github.com/venvk/python-pro/releases/latest/download/python-pro.mcpb) in
Claude Desktop, or select Claude Desktop in the command above.

</details>

<details>
<summary><strong>Claude Code without the plugin</strong></summary>

```sh
claude mcp add --scope user python-pro -- uvx --from git+https://github.com/venvk/python-pro@v0.0.5 python-pro
```

</details>

<details>
<summary><strong>Any other stdio client</strong></summary>

Set the command to `uvx` and the arguments to:

```json
["--from", "git+https://github.com/venvk/python-pro@v0.0.5", "python-pro"]
```

</details>

### Rules only

Copy [`.cursorrules`](.cursorrules), [`.windsurfrules`](.windsurfrules) or
[`.github/copilot-instructions.md`](.github/copilot-instructions.md) into your project. They guide the agent but
run no checks.

## What it enforces

| Area | The standard |
| --- | --- |
| **Types** | Everything is annotated. No `Any` or `Optional`. Generics are parametrized and nest at most 3 levels. |
| **Classes** | `__slots__` on every class, slotted dataclasses for records, `ClassVar` for constants. |
| **Imports** | Exact names at the top of the file, never whole modules or `*`. |
| **Design** | SOLID, composition, injected `Protocol` dependencies, DRY, KISS and YAGNI. |
| **Concurrency** | asyncio for waits, threads for blocking libraries, processes for CPU work. Always bounded, never blocking the loop. |
| **Libraries** | Your choice wins. Otherwise the lowest level that fits: standard library, then thin fast packages, then frameworks. |
| **Errors** | Specific exceptions, causes kept with `from`, no mutable defaults, no `assert` in production code. |
| **Security** | No `eval`, `shell=True`, unsafe pickle, weak hashes or secrets in source. |
| **Complexity** | Cyclomatic complexity up to 10, functions up to 60 statements, up to 7 parameters. |

Parsers check what can be measured. SOLID, naming and the concurrency model need judgement, so they are
rules for the agent and for the reviewer subagent. Read the [full standard](skills/python-pro/SKILL.md) and the
[rule reference](https://github.com/venvk/python-pro/wiki/Rules).

## What is inside

| Part | What it does |
| --- | --- |
| **Edit hooks** | Show the agent a file's dependents before an edit. Fix and check it afterwards. |
| **50 MCP tools** | Lint, fix, type analysis, security, complexity, dead code, dependency graph, scaffolding, tests and profiling. |
| **Language server** | Reports rule violations as you type. |
| **Six subagents** | `python-reviewer`, `type-hardener`, `async-auditor`, `refactor-modernizer`, `test-author`, `api-builder`. |
| **Skill and rule sheets** | The standard plus 24 topic sheets, chosen by what the code uses. |
| **`/python-pro:py-lint`** | Checks and fixes a file or directory on request. |

```mermaid
flowchart LR
    A[Agent edits a file] --> B[Codemods]
    B --> C[Ruff fix] --> D[Black] --> E[Checks]
    E -->|Clean| F[Silence]
    E -->|Issues| G[Short report to the agent]
    G --> A
```

The linters are Ruff, Black, isort, mypy, Pyright, Pylint, Flake8 and Vulture. The edit hook uses Ruff, Black and
the built-in checks to stay fast. Ask for `lint_file` to run all eight.

## Settings

Set these variables before starting your editor or agent. All are off by default.

| Variable | Effect |
| --- | --- |
| `PYTHON_PRO_ADD_SLOTS=1` | Insert `__slots__` automatically instead of reporting it. |
| `PYTHON_PRO_UNSAFE_FIXES=1` | Allow Ruff fixes that may change behavior. |
| `PYTHON_PRO_RUN_ON_EDIT=1` | Run the edited script after each edit and report its errors. |
| `PYTHON_PRO_NO_CACHE=1` | Check files again even if they have not changed. |

Your project's own Ruff settings apply when it has them.

## Command line

```sh
git clone https://github.com/venvk/python-pro.git && cd python-pro
scripts/run-cli.sh cli lint /path/to/app.py    # report only
scripts/run-cli.sh cli fix /path/to/app.py     # edits the file in place
scripts/run-cli.sh cli.validator /path/to/src  # rules only
```

## Estimated token savings

![Estimated tokens per edit without and with python-pro. For 300 lines, 5,500 vs 2,550 (54% saved). For 1,000 lines, 12,000 vs 4,000 (67%). For 3,000 lines, 25,000 vs 8,000 (68%).](assets/token-savings.svg)

These are estimates, not measurements. They assume the agent would otherwise reread and rewrite the file to fix
routine issues. Agents that already make small edits may save less.

## What runs on your machine

- **Edits files.** The edit hook changes the Python file that was just edited. `lint` and `validate` tools never write.
- **Installs tools once** from PyPI, at the versions in [`requirements.txt`](requirements.txt), into the plugin's data folder.
- **Runs your code only on request**, through the test and runtime tools or `PYTHON_PRO_RUN_ON_EDIT=1`. They use your
  account's permissions and are not a sandbox.
- **Sends nothing.** There is no telemetry and no backend. See the [privacy policy](PRIVACY.md).

Something wrong? See [troubleshooting](https://github.com/venvk/python-pro/wiki/Troubleshooting) or
[open an issue](https://github.com/venvk/python-pro/issues).

## Find it elsewhere

[Claude Directory](https://claude.ai/customize/plugins/id/ed2e35c4-3ec6-44b4-ade2-8c13a9a7959f%40anthropic-plugin-directory?via=directory) ·
[Official MCP Registry](https://registry.modelcontextprotocol.io/?q=io.github.venvk%2Fpython-pro) ·
[Glama](https://glama.ai/mcp/servers/@venvk/python-pro) ·
[mcpservers.org](https://mcpservers.org/servers/venvk/python-pro) ·
[mcprush](https://mcprush.com/venvk/python-pro-mcp)

<sub>Released under the [MIT license](LICENSE). Not affiliated with or endorsed by the Python Software Foundation.</sub>
