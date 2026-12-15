# Python Pro Review

Review a Python 3.11+ diff before you merge. Claude follows the changed code
through its callers and tests, then lists findings in order of impact: the file
and line, the input that triggers the problem, the expected and actual behavior,
and the smallest fix with a regression test.

## Review a change

Run `/python-pro-review:review` to review the current changes, or name a target:
`/python-pro-review:review pricing.py`.

Suppose callers pass `0` to disable retries, and a change in `client.py`
replaces the explicit default with `retries = limit or 3`.

> **client.py, line 42** - A request with `limit=0` now retries three times.
> Use `retries = 3 if limit is None else limit`. Add a test that checks both
> cases: zero disables retries and `None` keeps the default of three.

Claude separates what it observed in your test output from what it predicts by
reading the code, and names the cases it could not verify.

## Specialist reviews

Ask Claude to use a specialist for a narrower review.

| Agent | Example request |
| --- | --- |
| `python-reviewer` | Check whether the new defaults change existing callers. |
| `async-auditor` | Trace cancellation while a worker holds a connection. |
| `type-hardener` | Find where a nullable value reaches a required field. |
| `api-builder` | Compare the new response with the existing client contract. |
| `refactor-modernizer` | Check that the rewrite preserves exception behavior. |
| `test-author` | Draft a regression test for a zero retry limit. |

## Scope

This edition contains the review command, six agents and the Python Pro skill.
It ships only instruction text: no executables, no background processes and no
external services, so adding it from the Claude Directory is all the setup it
needs.

The [full Python Pro project](https://github.com/venvk/python-pro) adds local
linting, automated fixes and editor integration.

## Links

- [Documentation](https://github.com/venvk/python-pro/tree/main/python-pro-review)
- [Support](https://github.com/venvk/python-pro/issues)
- [Terms of service](https://github.com/venvk/python-pro/blob/main/LICENSE)
- [Privacy policy](https://github.com/venvk/python-pro/blob/main/python-pro-review/PRIVACY.md)
