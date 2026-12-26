import asyncio
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.remote_select_options import RemoteSelect
from pyweb.remote_selection_form import SelectionField,RemoteSelectionForm

def run(coro):return asyncio.run(coro)
def service(allow=lambda p:True,hydrate=None,timeout=15):
    return RemoteSelect(lambda *a:[],hydrate or (lambda p,ids:[{"id":i,"label":i,"disabled":i=="off"} for i in ids if i!="missing"]),lambda p,r:r,allow,timeout=timeout)
def form(**options):
    return RemoteSelectionForm({"roles":SelectionField(service(),minimum=1),"teams":SelectionField(service(),required=False,allow_disabled=True)},**options)
def test_multiple():
    assert run(form().validate("u",{"roles":["b","a"],"teams":["off"]}))=={"roles":["b","a"],"teams":["off"]}
def test_optional():
    assert run(form().validate("u",{"roles":["a"]}))=={"roles":["a"]}
def test_invalid():
    for data in ({},{"roles":[]},{"roles":["off"]},{"roles":["missing"]},{"roles":["a","a"]},{"roles":["a"],"unknown":[]}):
        with pytest.raises(ValueError):run(form().validate("u",data))
def test_preflight():
    f=RemoteSelectionForm({"a":SelectionField(service(hydrate=lambda *a:pytest.fail("Hydrated before authorization"))),"b":SelectionField(service(lambda p:False))})
    with pytest.raises(PermissionError):run(f.validate("u",{"a":["x"],"b":["y"]}))
def test_budget():
    with pytest.raises(ValueError):run(form(maximum_ids=1).validate("u",{"roles":["a"],"teams":["b"]}))
def test_changes():
    r=run(form().changes("u",{"roles":["gone","a"]},{"roles":["b","a"]}))
    assert r["roles"]=={"selected":["b","a"],"added":["b"],"removed":["gone"],"retained":["a"]}
def test_schema():
    f=form();f.schema()["roles"]["required"]=False
    assert f.schema()["roles"]["required"]
def test_timeout():
    async def slow(p):await asyncio.sleep(10)
    f=RemoteSelectionForm({"a":SelectionField(service(slow))},timeout=.01)
    with pytest.raises(TimeoutError):run(f.validate("u",{"a":[]}))
def test_swallowed_timeout():
    async def slow(p):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:return True
    with pytest.raises(TimeoutError):run(service(slow,timeout=.01).selected_options("u",[]))
def test_http():
    app=FastAPI();f=form()
    @app.post("/")
    def endpoint(data=Depends(f.dependency(lambda:"u"))):return data
    with TestClient(app) as c:
        assert c.post("/",json={"roles":["a"]}).json()=={"roles":["a"]}
        assert c.post("/",json={"roles":["off"]}).status_code==422
