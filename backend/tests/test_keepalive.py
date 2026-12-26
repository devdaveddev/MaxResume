"""Keep-alive: pings the public health URL, survives failures, only runs on Render."""

import asyncio

from fastapi.testclient import TestClient

from app import keepalive, main


def test_pings_health_and_survives_failures(monkeypatch):
    calls = []

    def fake_ping(url):
        calls.append(url)
        if len(calls) == 1:
            raise OSError("temporary failure")
        return 200

    monkeypatch.setattr(keepalive, "ping", fake_ping)

    async def run():
        task = asyncio.create_task(keepalive.keep_alive("https://example.test/", 0.01))
        async with asyncio.timeout(5):
            while len(calls) < 3:
                await asyncio.sleep(0.01)
        task.cancel()

    asyncio.run(run())
    assert set(calls) == {"https://example.test/api/health"}


def test_only_starts_when_public_url_is_known(monkeypatch):
    started = []

    async def fake_keep_alive(url, interval):
        started.append((url, interval))

    monkeypatch.setattr(main, "keep_alive", fake_keep_alive)
    monkeypatch.setattr(main.settings, "render_external_url", "")
    with TestClient(main.app):
        pass
    assert started == []

    monkeypatch.setattr(main.settings, "render_external_url", "https://example.test")
    with TestClient(main.app) as c:
        c.get("/api/health")
    assert started == [("https://example.test", 600)]
