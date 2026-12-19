# Network: sockets and streams

## Choose the level

- Raw TCP, UDP, Unix sockets or a custom protocol: `asyncio.open_connection`,
  `asyncio.start_server` and `create_datagram_endpoint`. Use `socket` for synchronous code
  and socket options, `selectors` for a hand-written loop.
- HTTP: a tested client such as `httpx`. Do not parse HTTP, TLS or WebSocket frames by hand.
- Go lower only when it removes real cost or the protocol requires it. Say what it buys.

```python
async def ask(host: str, port: int, request: bytes) -> bytes:
    """Send one length-prefixed frame and read the reply."""
    async with timeout(5):
        reader, writer = await open_connection(host, port)
        try:
            writer.write(len(request).to_bytes(4, "big") + request)
            await writer.drain()
            size: int = int.from_bytes(await reader.readexactly(4), "big")
            if size > MAX_FRAME:
                raise ValueError(f"Frame of {size} bytes exceeds {MAX_FRAME}")
            return await reader.readexactly(size)
        finally:
            writer.close()
            await writer.wait_closed()
```

## Rules

- TCP is a byte stream: `recv(n)` may return less than one message. Frame messages with a
  length prefix or a delimiter, and loop or use `readexactly` / `readuntil`.
- `sendall`, not `send`. With streams, `await writer.drain()` for back-pressure.
- Check a length from the peer against a maximum before allocating memory.
- Set a timeout on connect, read and write. Close sockets with `with` or `finally`.
- Use `ssl.create_default_context()` for TLS. Never disable verification.
- Listen on `127.0.0.1` unless the service must be reachable from outside.
- Use `memoryview`, `recv_into` and `struct.Struct` in hot paths, after profiling.
