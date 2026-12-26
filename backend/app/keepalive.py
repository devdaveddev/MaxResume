"""Keep-alive for free hosting that sleeps when idle (e.g. Render after ~15 minutes).

Pings the app's own public URL, so the request passes through the host's proxy and counts as
inbound traffic. It keeps a running instance awake; it cannot wake one that is already asleep.
"""

from __future__ import annotations

import asyncio
import logging
import urllib.request

log = logging.getLogger("maxresume.keepalive")

PING_TIMEOUT_S = 30


def ping(url: str) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "MaxResume-keepalive/1.0"})
    with urllib.request.urlopen(req, timeout=PING_TIMEOUT_S) as r:
        return r.status


async def keep_alive(base_url: str, interval_s: float) -> None:
    """Ping until cancelled. A failed ping is logged and retried at the next interval."""
    url = f"{base_url.rstrip('/')}/api/health"
    log.info("Keep-alive started", extra={"url": url, "interval_s": interval_s})
    while True:
        await asyncio.sleep(interval_s)
        try:
            await asyncio.to_thread(ping, url)
        except Exception as e:  # noqa: BLE001
            log.warning("Keep-alive ping failed", extra={"url": url, "reason": str(e)})
