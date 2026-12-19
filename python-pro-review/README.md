# Python Pro Review

**A senior Python reviewer for your next merge.** Ask for a review and Claude follows each change
through its callers and tests. It reports defects that matter, not style preferences: the line, the
input that breaks it, the expected and actual behavior, the smallest fix and a regression test.

## Start a review

| You want to | Type |
| --- | --- |
| Review your current changes | `/python-pro-review:review` |
| Review one file or function | `/python-pro-review:review pricing.py` |
| Ask a narrow question | "Use the async-auditor to trace cancellation in worker.py" |

## What a finding looks like

Suppose callers pass `0` to disable retries, and a change in `client.py` introduces
`retries = limit or 3`.

> **client.py, line 42.** A request with `limit=0` now retries three times instead of never.
> Use `retries = 3 if limit is None else limit`. Add a test for both cases: zero disables
> retries, and `None` keeps the default of three.

Claude separates what it saw in your test output from what it predicts by reading the code. It
names the cases it could not verify. If it finds no defect, it says so.

## What it looks for

- **Values and types:** zero, `False` or an empty list mistaken for a missing value, nullable values
  that reach a required field, annotations that do not match every return.
- **Failures:** swallowed exceptions, lost causes, resources that leak on an early return.
- **Concurrency:** blocked event loops, unbounded tasks, races between threads, CPU-bound work in threads.
- **Design:** responsibilities that belong apart, business logic that builds its own clients,
  subclasses that break their base's contract, abstractions nobody needs yet.
- **Performance:** queries, reads or tasks repeated for every item in a loop.

## Six specialists

| Agent | Example request |
| --- | --- |
| `python-reviewer` | Check whether the new defaults change existing callers. |
| `async-auditor` | Trace cancellation while a worker holds a connection. |
| `type-hardener` | Find where a nullable value reaches a required field. |
| `api-builder` | Compare the new response with the existing client contract. |
| `refactor-modernizer` | Check that the rewrite preserves exception behavior. |
| `test-author` | Draft a regression test for a zero retry limit. |

## What it runs, sends and changes

The plugin is instruction text: one command, six agents and one skill. It ships no executables,
hooks or servers, contacts no external service and needs no setup. The review command and the agents
leave your files unchanged. The skill also guides Claude when you ask it to write Python, and those
edits follow your workspace permissions.

It works with Python 3.11 and later. For automatic fixes, linters and live diagnostics, see the
[full Python Pro project](https://github.com/venvk/python-pro).

## Links

- [Documentation](https://github.com/venvk/python-pro/tree/main/python-pro-review)
- [Support](https://github.com/venvk/python-pro/issues)
- [Privacy policy](https://github.com/venvk/python-pro/blob/main/python-pro-review/PRIVACY.md)
- [Terms](https://github.com/venvk/python-pro/blob/main/LICENSE)
