---
name: python-pro
description: Use when writing, modifying or reviewing Python 3.11+ code, especially typed interfaces, nullable values, exception handling and asynchronous resource management.
---

# Python Pro

Read the target, a representative caller and the nearest test before changing
behavior. Identify the return values, exceptions and side effects the caller
depends on. Follow the project's Python version and local conventions.

## Types and values

- Annotate parameters, return values and fields. Narrow external data before
  passing it into typed code. Express a nullable value as `T | None`.
- Distinguish a missing field from an explicit null when the contract does.
  Preserve valid zero, false and empty values. Keep monetary amounts as `Decimal`.
- Prefer exact imports at module scope. Use `ClassVar` for shared constants and
  slotted records for fixed fields when callers do not add attributes.
- Parametrize generics and nest types at most three levels deep. Name a deeper shape
  with a type alias, dataclass or `TypedDict`.

For a timeout where zero means immediate expiry, default only the missing value.

```python
def effective_timeout(seconds: float | None) -> float:
    """Use the default timeout only when the caller omits a value."""
    return 30.0 if seconds is None else seconds
```

Check `None`, zero and a positive fractional value. If a negative timeout has
no defined meaning, establish the expected behavior with the caller first.

## Design and libraries

- Give each function and class one reason to change. Pass clients, clocks and
  repositories in as small `Protocol` types. Prefer composition to inheritance.
- Build only what the task needs. One implementation with one caller needs no interface.
- Use the library that the user names or the project already has. With no choice made,
  propose the lowest level that fits: the standard library, then a thin package such
  as `httpx` or `asyncpg`, then a framework. Say what the choice buys.

## Failures and resource use

- Catch the specific errors a function can handle. Preserve the original cause
  when translating an exception. Keep cleanup on every exit path.
- Use asyncio for many waits, threads for blocking libraries and processes for
  CPU-bound Python. Keep blocking calls off the event loop. Protect state shared between
  threads.
- Bound concurrent work at the point where resources are acquired. Check that
  cancellation releases each resource and leaves no unobserved child task.
- For a refactor, compare observable behavior at the public boundary. For a bug
  fix, choose a test that fails on the original input and passes with the fix.

Report what changed and which checks actually ran. Label proposed checks when
execution results are unavailable.
