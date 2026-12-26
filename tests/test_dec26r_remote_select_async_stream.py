import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.remote_select_options import RemoteSelect

def service(search=None,hydrate=None,**options):
    async def default_search(p,q,o,n):
        for i in range(o,o+n):yield str(i)
    async def default_hydrate(p,ids):
        for key in reversed(ids):yield key
    return RemoteSelect(search or default_search,hydrate or default_hydrate,
                        lambda p,r:{"id":r,"label":"Option "+r},lambda p:p=="a",**options)

def run(coro):return asyncio.run(coro)

def test_async_search():
    page=run(service().search_options("a",limit=2))
    assert [r["id"] for r in page["items"]]==["0","1"]
    assert page["next_offset"]==2

def test_async_hydration_order():
    assert [r["id"] for r in run(service().selected_options("a",["2","1"]))["items"]]==["2","1"]

def test_stream_closed_on_overflow():
    closed=[]
    async def search(*args):
        try:
            for i in range(100):yield str(i)
        finally:closed.append(True)
    with pytest.raises(ValueError,match="limit"):run(service(search=search).search_options("a",limit=2))
    assert closed==[True]

def test_hydration_overflow():
    async def hydrate(*args):
        yield "a";yield "b"
    with pytest.raises(ValueError,match="limit"):run(service(hydrate=hydrate).selected_options("a",["a"]))

def test_timeout_closes_stream():
    closed=[]
    async def search(*args):
        try:
            yield "a"
            await asyncio.sleep(10)
        finally:closed.append(True)
    with pytest.raises(TimeoutError):run(service(search=search,timeout=.02).search_options("a"))
    assert closed==[True]

def test_cancel_closes_stream():
    async def main():
        started=asyncio.Event();closed=[]
        async def search(*args):
            try:
                started.set();await asyncio.sleep(10);yield "a"
            finally:closed.append(True)
        task=asyncio.create_task(service(search=search).search_options("a"))
        await started.wait();task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert closed==[True]
    run(main())

def test_sync_compatibility():
    page=run(service(search=lambda *args:["a"]).search_options("a"))
    assert page["items"][0]["id"]=="a"

def test_async_selection_validation():
    assert run(service().validate_selection("a",["1","2"]))==("1","2")

def test_authorization_before_stream():
    async def search(*args):
        pytest.fail("Unauthorized stream");yield "a"
    with pytest.raises(PermissionError):run(service(search=search).search_options("b"))

def test_http_timeout_private():
    async def search(*args):
        await asyncio.sleep(10);yield "a"
    app=FastAPI();service(search=search,timeout=.01).install(app,"/options",lambda:"a")
    response=TestClient(app).get("/options")
    assert response.status_code==503 and response.headers["cache-control"]=="private, no-store"
