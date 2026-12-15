---
description: Lint, validate and fix a Python file or directory using python-pro.
---

Treat `$ARGUMENTS` as one path relative to the current project or an absolute path.
If empty, ask for a file or directory before running checks. Confirm the target exists.

Use the plugin checkout for imports and tools. Set `target` to the supplied path as
a quoted argument. Run these checks from the user's project directory.

```sh
root="${CLAUDE_PLUGIN_ROOT}"
export PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}"
export PATH="$root/.venv/bin:$PATH"
python3 -m cli lint "$target"
```

Run the AST check even if lint reported issues. For a directory, use
`python3 -m cli.validator "$target"`. For a single file, use

```sh
python3 -c 'from pathlib import Path
from sys import argv
from cli.validator import PythonProValidator, print_reports
print_reports([PythonProValidator.validate(Path(argv[1]))])' "$target"
```

Read the validator summary even when the command exits successfully. Follow
`skills/python-pro/SKILL.md` in the plugin checkout. Fix findings within the target,
preserve behavior, review the diff and rerun both checks. Report remaining findings
and tool failures separately. A missing or failed tool leaves its check incomplete.
