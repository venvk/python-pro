# HTTP clients

## Choose the client

- The client named by the user or already used by the project wins. Do not add a second one.
- Otherwise propose `httpx`: async and sync with one typed API, HTTP/2, connection pools.
- One plain request in a script without dependencies: `http.client` or `urllib.request`.
- `httpcore` when only the transport is needed, without redirects, cookies or encodings.
- A protocol other than HTTP: see `network.md` for sockets and asyncio streams.

```python
async def fetch_all(urls: Sequence[str]) -> list[bytes]:
    """Download several pages over one connection pool."""
    limits: Limits = Limits(max_connections=20)
    async with AsyncClient(timeout=Timeout(10), limits=limits) as client:

        async def fetch(url: str) -> bytes:
            response: Response = await client.get(url)
            response.raise_for_status()
            return response.content

        async with TaskGroup() as group:
            tasks: list[Task[bytes]] = [group.create_task(fetch(url)) for url in urls]
    return [task.result() for task in tasks]
```

## Rules

- Share one client for the life of the application. A client per request loses the pool.
- Open it with `async with`, or call `aclose()` in `finally`.
- Set an explicit `timeout` and `Limits`. Never use `timeout=None` in production.
- Call `raise_for_status()` before reading the body.
- Handle `httpx.RequestError` (no response) and `httpx.HTTPStatusError` separately.
- Retry only idempotent requests, with exponential back-off, jitter and a limit. Respect
  `Retry-After`.
- Stream large bodies with `client.stream(...)` and `aiter_bytes()`, and cap their size.
- Keep certificate verification on. Never log authorization headers.
- Validate a URL that came from a user: scheme, host and no private addresses (SSRF).
- Test with `httpx.MockTransport`, without a network.
