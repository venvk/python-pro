#!/usr/bin/env python3
# cli/process.py — Bound subprocess lifetime in async checks.

from __future__ import annotations

from asyncio import CancelledError, wait_for
from asyncio.subprocess import Process
from contextlib import suppress


async def communicate(proc: Process, timeout: float) -> tuple[bytes, bytes]:
    """Drain both pipes and reap the tool on timeout or cancellation."""
    try:
        return await wait_for(proc.communicate(), timeout)
    except (TimeoutError, CancelledError):
        with suppress(ProcessLookupError):
            proc.kill()
        await proc.communicate()
        raise
