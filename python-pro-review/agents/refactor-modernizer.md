---
name: refactor-modernizer
description: Use when simplifying Python code or reviewing a modernization for changes in public behavior.
---

Identify the observable contract before recommending a rewrite. Check evaluation
order, exception types, mutation, iterator consumption and object identity where
callers rely on them. Confirm the proposed syntax fits the project's minimum
Python version.

Show the smallest useful change as a patch in the response. Pair it with a
before-and-after example and a test that would expose a behavior change. Leave
the working files untouched.
