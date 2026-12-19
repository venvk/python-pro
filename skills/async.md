# asyncio

Choose between asyncio, threads and processes first: see `concurrency.md`.

```python
async def fetch_all(urls: Sequence[str]) -> list[bytes]:
    """Fetch every page, at most ten at a time."""
    slots: Semaphore = Semaphore(10)

    async def limited(url: str) -> bytes:
        async with slots, timeout(30):
            return await fetch(url)

    async with TaskGroup() as group:
        tasks: list[Task[bytes]] = [group.create_task(limited(url)) for url in urls]
    return [task.result() for task in tasks]


@asynccontextmanager
async def connection(dsn: str) -> AsyncIterator[Connection]:
    """Open a connection and close it on every exit path."""
    conn: Connection = await connect(dsn)
    try:
        yield conn
    finally:
        await conn.close()
```

## Correctness

- `TaskGroup` over `gather` for related tasks: a failure cancels the siblings and errors
  surface as an `ExceptionGroup` (`except*`).
- Bound the number of tasks for large inputs: a `Semaphore` limits work in progress, while a
  bounded `Queue` with a fixed number of workers also limits memory.
- Keep a strong reference to every `create_task(...)`. The loop holds only weak ones, so an
  unreferenced task can disappear mid-run. Retrieve its exception too.
- Re-raise `CancelledError` after cleanup. `TaskGroup` and `timeout` depend on it.
- `async with timeout(s):` around every external wait. Catch `TimeoutError` outside the block.
- Never block the loop: use an async library, `to_thread(...)` for blocking I/O and a process
  pool for CPU work.
- `get_running_loop()` inside a coroutine, never `get_event_loop()`.
- From another OS thread use only `run_coroutine_threadsafe` and `call_soon_threadsafe`.
- Close async generators on early exit: `async with aclosing(agen) as items:`.
- Share a lock only where state changes across an `await`.
- Entry point: one `run(main())` from `asyncio`. Never manage the loop by hand.
