import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pyweb.pagination_async_resource import AsyncPageResource


def build(**options):
    async def fetch(actor, offset, size):
        rows = [{"id": n, "owner": actor} for n in range(3)]
        async def stream():
            for row in rows[offset:offset+size]:
                yield row
        return len(rows), stream()
    async def serialize(actor, row):
        assert row["owner"] == actor
        return {"id": row["id"]}
    return AsyncPageResource(fetch, serialize, lambda actor: actor == "allowed",
                             url="/items", default_size=2, **options)


def test_async_fetch_serialize():
    result = asyncio.run(build().resource("allowed", page=2))
    assert result["data"] == [{"id": 2}]
    assert result["meta"]["total"] == 3


def test_authorization_before_fetch():
    with pytest.raises(PermissionError):
        asyncio.run(build().resource("denied"))


def test_sync_callbacks():
    p = AsyncPageResource(lambda actor, offset, size: (1, [actor]),
                          lambda actor, row: row, lambda actor: True, url="/items")
    assert asyncio.run(p.resource("ok"))["data"] == ["ok"]


def test_excess_rows_close_iterator():
    closed = []
    async def stream():
        try:
            yield 1
            yield 2
        finally:
            closed.append(True)
    p = AsyncPageResource(lambda *args: (1, stream()), lambda a, x: x,
                          lambda a: True, url="/items")
    with pytest.raises(ValueError):
        asyncio.run(p.resource("ok"))
    assert closed == [True]


def test_unique_identity():
    p = build(identity=lambda actor, row: 1)
    with pytest.raises(ValueError):
        asyncio.run(p.resource("allowed"))


def test_response_privacy():
    response = asyncio.run(build().response("allowed"))
    assert response.headers["cache-control"] == "private, no-store"


def test_response_budget():
    with pytest.raises((ValueError, OverflowError)):
        asyncio.run(build(maximum_bytes=1).response("allowed"))


def test_http_routes():
    app = FastAPI()
    p = build()
    p.install(app, "/items", lambda: "allowed")
    p.install(app, "/denied", lambda: "denied")
    p.install(app, "/anonymous", lambda: None)
    client = TestClient(app)
    assert client.get("/items?page=2").json()["data"] == [{"id": 2}]
    assert client.get("/items?page=1&page=2").status_code == 400
    assert client.get("/denied").status_code == 403
    assert client.get("/anonymous").status_code == 401


def test_invalid_size():
    with pytest.raises(ValueError):
        asyncio.run(build().resource("allowed", size=101))


def test_incomplete_page():
    p = AsyncPageResource(lambda *args: (3, []), lambda a, x: x,
                          lambda a: True, url="/items")
    with pytest.raises(ValueError):
        asyncio.run(p.resource("ok"))
