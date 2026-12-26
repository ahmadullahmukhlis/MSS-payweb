import asyncio
import time
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.remote_select_options import RemoteSelect
from pyweb.remote_selection_form import SelectionField,RemoteSelectionForm

def run(c):return asyncio.run(c)
async def swallow(*a):
    try:await asyncio.sleep(10)
    except asyncio.CancelledError:return True

def never(*a):pytest.fail("Callback after deadline")
def service(*,allow=lambda p:True,search=lambda *a:[],hydrate=lambda p,ids:[{"id":i,"label":i} for i in ids],project=lambda p,r:r,timeout=.02):
    return RemoteSelect(search,hydrate,project,allow,timeout=timeout)

def test_late_search_authorization():
    with pytest.raises(TimeoutError):run(service(allow=swallow,search=never).search_options("u"))

def test_late_hydration_authorization():
    with pytest.raises(TimeoutError):run(service(allow=swallow,hydrate=never).selected_options("u",["x"]))

def test_late_provider():
    async def search(*a):
        await swallow()
        return [{"id":"a","label":"A"}]
    with pytest.raises(TimeoutError):run(service(search=search,project=never).search_options("u"))

def test_late_stream_read():
    closed=[]
    async def search(*a):
        try:
            await swallow()
            yield {"id":"a","label":"A"}
            pytest.fail("Read after deadline")
        finally:closed.append(True)
    with pytest.raises(TimeoutError):run(service(search=search,project=never).search_options("u"))
    assert closed==[True]

def test_late_projection():
    calls=[]
    async def project(p,r):
        calls.append(r["id"])
        await swallow()
        return r
    with pytest.raises(TimeoutError):run(service(project=project).selected_options("u",["a","b"]))
    assert calls==["a"]

def test_blocked_event_loop():
    async def allow(p):time.sleep(.05);return True
    with pytest.raises(TimeoutError):run(service(allow=allow,search=never).search_options("u"))

def test_form_preflight_deadline():
    f=RemoteSelectionForm({"a":SelectionField(service(allow=swallow,timeout=1,hydrate=never)),
                           "b":SelectionField(service(allow=never,hydrate=never,timeout=1))},timeout=.02)
    with pytest.raises(TimeoutError):run(f.validate("u",{"a":["x"],"b":["y"]}))

def test_form_inherited_deadline():
    async def hydrate(*a):
        await swallow()
        return [{"id":"x","label":"X"}]
    f=RemoteSelectionForm({"a":SelectionField(service(hydrate=hydrate,timeout=1)),
                           "b":SelectionField(service(hydrate=never,timeout=1))},timeout=.02)
    with pytest.raises(TimeoutError):run(f.validate("u",{"a":["x"],"b":["y"]}))

def test_context_reset():
    async def main():
        with pytest.raises(TimeoutError):await service(allow=swallow).selected_options("u",[])
        assert (await service(timeout=1).selected_options("u",["x"]))["items"][0]["id"]=="x"
    run(main())

def test_http_private():
    app=FastAPI()
    f=RemoteSelectionForm({"a":SelectionField(service(allow=swallow,hydrate=never,timeout=1))},timeout=.02)
    @app.post("/")
    def endpoint(data=Depends(f.dependency(lambda:"u"))):return data
    with TestClient(app) as c:
        r=c.post("/",json={"a":["x"]})
        assert r.status_code==503 and r.headers["cache-control"]=="private, no-store"
