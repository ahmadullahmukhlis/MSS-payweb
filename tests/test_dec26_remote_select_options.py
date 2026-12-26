import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pyweb.remote_select_options import RemoteSelect


ROWS = [
    {"id": "a", "label": "Alpha", "owner": "one"},
    {"id": "b", "label": "Beta", "owner": "one"},
    {"id": "c", "label": "Confidential", "owner": "two"},
]


def service(**options):
    async def search(actor, query, offset, limit):
        return [row for row in ROWS if row["owner"] == actor and query.lower() in row["label"].lower()][offset:offset+limit]
    def hydrate(actor, ids):
        return [row for row in ROWS if row["owner"] == actor and row["id"] in ids]
    return RemoteSelect(search, hydrate, lambda a, row: {"id": row["id"], "label": row["label"]},
                        lambda a: a == "one", maximum=2, **options)


def test_search_paging():
    data = asyncio.run(service().search_options("one", limit=1))
    assert data["items"] == [{"id": "a", "label": "Alpha", "disabled": False}]
    assert data["next_offset"] == 1
    assert asyncio.run(service().search_options("one", offset=1, limit=1))["next_offset"] is None


def test_search_filter():
    assert asyncio.run(service().search_options("one", query=" beta "))["items"][0]["id"] == "b"


def test_hydrate_order_and_private_records():
    data = asyncio.run(service().selected_options("one", ["b", "c", "a"]))
    assert [row["id"] for row in data["items"]] == ["b", "a"]


def test_authorization():
    with pytest.raises(PermissionError):
        asyncio.run(service().search_options("two"))


def test_duplicate_ids():
    with pytest.raises(ValueError):
        asyncio.run(service().selected_options("one", ["a", "a"]))


def test_invalid_id():
    with pytest.raises(ValueError):
        asyncio.run(service().selected_options("one", ["../a"]))


def test_projection_is_allowlisted():
    p = RemoteSelect(lambda *args: ROWS[:1], lambda *args: [], lambda a, row: row, lambda a: True)
    with pytest.raises(ValueError):
        asyncio.run(p.search_options("one"))


def test_callback_limit():
    p = RemoteSelect(lambda *args: ROWS, lambda *args: [], lambda a, row: row, lambda a: True)
    with pytest.raises(ValueError):
        asyncio.run(p.search_options("one", limit=1))


def test_selected_budget():
    with pytest.raises(ValueError):
        asyncio.run(service(max_selected=1).selected_options("one", ["a", "b"]))


def test_http():
    app = FastAPI()
    service().install(app, "/options", lambda: "one")
    service().install(app, "/private", lambda: None)
    client = TestClient(app)
    response = client.get("/options?q=alpha")
    assert response.json()["items"][0]["id"] == "a"
    assert response.headers["cache-control"] == "private, no-store"
    assert client.get("/options/selected?id=b&id=a").json()["items"][0]["id"] == "b"
    assert client.get("/options?limit=1&limit=2").status_code == 400
    assert client.get("/private").status_code == 401
