---
description: Lint, validate and fix a Python file or directory using python-pro.
argument-hint: "<file or directory>"
---

Treat `$ARGUMENTS` as one path relative to the current project or an absolute path.
If empty, ask for a file or directory before running checks. Confirm the target exists.

Run both checks from the user's project directory with the path as a quoted argument.
The launcher uses the plugin's own tools and installs them on the first run.

```sh
bash "${CLAUDE_PLUGIN_ROOT}/scripts/run-cli.sh" cli lint "<target>"
bash "${CLAUDE_PLUGIN_ROOT}/scripts/run-cli.sh" cli.validator "<target>"
```

Run the second check even if the first reports issues, and read its summary even when it
exits successfully. Follow the `python-pro` skill. Fix findings within the target, preserve
behavior, review the diff and rerun both checks. Report remaining findings and tool
failures separately. A missing or failed tool leaves its check incomplete.
