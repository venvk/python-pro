# Concurrency: asyncio, threads, processes

## Choose by what the code waits for

- Start sequential. Add concurrency for a measured wait or a measured CPU cost.
- Many network or timer waits: `asyncio`, one thread, thousands of tasks.
- A blocking library or file I/O: threads, through `asyncio.to_thread` or a
  `ThreadPoolExecutor`. The GIL is released during the wait.
- CPU-bound pure Python: `ProcessPoolExecutor`. Threads do not speed it up under the GIL.
- CPU-bound C code that releases the GIL (hashing, compression, NumPy): threads suffice.
- Free-threaded builds (3.13t and later) run Python threads in parallel. Then every shared
  mutable object needs a lock: do not rely on the GIL for correctness.
- Mixed load: run the event loop for I/O and send CPU work to a process pool.

```python
async def digest_all(
    urls: Sequence[str], client: AsyncClient, pool: ProcessPoolExecutor
) -> list[str]:
    """Download concurrently and parse in separate processes."""
    loop: AbstractEventLoop = get_running_loop()
    slots: Semaphore = Semaphore(20)

    async def digest(url: str) -> str:
        async with slots, timeout(30):
            response: Response = await client.get(url)
        return await loop.run_in_executor(pool, parse, response.content)

    async with TaskGroup() as group:
        tasks: list[Task[str]] = [group.create_task(digest(url)) for url in urls]
    return [task.result() for task in tasks]
```

## asyncio

- `TaskGroup` for related tasks: one failure cancels the rest and no task is orphaned.
- Bound the fan-out with a `Semaphore` or a fixed number of workers on a bounded `Queue`.
- Put a deadline on every external wait with `asyncio.timeout(...)`.
- Never call blocking code in a coroutine. The validator reports `blocking_call`.
- Keep a reference to every task you create. Re-raise `CancelledError` after cleanup.
- `asyncio` locks and queues coordinate tasks in one loop. They are not thread-safe.

## Threads

- Use `ThreadPoolExecutor(max_workers=...)` in a `with` block, not bare `Thread` objects.
- Pass data through `queue.Queue(maxsize=...)`. Share state only under `threading.Lock`,
  held briefly and always with `with`.
- `x += 1` on shared state is a race even with the GIL.
- Acquire several locks in one fixed order, or redesign so that one is enough.
- From a thread to the loop: `run_coroutine_threadsafe` or `call_soon_threadsafe` only.
- Stop workers with an `Event`. Daemon threads lose work at exit.

## Processes

- Submit module-level functions with small picklable arguments. Pass a path or
  `shared_memory`, not a large object. Batch small jobs with `map(..., chunksize=...)`.
- Guard the entry point with `if __name__ == "__main__":`.
- Use the `spawn` or `forkserver` start method. `fork` in a process with threads deadlocks.
- Call `future.result()`: an exception in a worker is silent until then.
- Create a pool once and reuse it. Starting a process costs tens of milliseconds.
