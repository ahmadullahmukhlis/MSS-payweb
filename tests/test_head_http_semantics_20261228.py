import pytest
import threading
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import core_router_head_response as m

ROW={"size":12,"media_type":"text/plain","etag":'"a"',"last_modified":"Wed, 01 Jan 2020 00:00:00 GMT","cache_control":"private, no-cache"}

def test_legacy_route_uses_full_validated_metadata():
    app=FastAPI()
    m.register_head(app,"/object",lambda _:ROW,name="object")
    response=TestClient(app).head("/object")
    assert response.status_code==200 and response.content==b""
    assert response.headers["etag"]=='"a"'
    assert response.headers["cache-control"]=="private, no-cache"

def test_invalid_metadata_private():
    app=FastAPI()
    m.register_head(app,"/bad",lambda _:{"size":-1},name="bad")
    r=TestClient(app).head("/bad")
    assert r.status_code==500 and r.headers["cache-control"]=="no-store"

def test_conditional_date_and_etag_precedence():
    r=m.head_conditional_response(ROW,if_modified_since=ROW["last_modified"])
    assert r.status_code==304 and "content-length" not in r.headers
    assert m.head_conditional_response(ROW,'"b"',if_modified_since=ROW["last_modified"]).status_code==200
    assert m.head_conditional_response(ROW,if_modified_since="bad").status_code==200

def test_repeated_conditions_and_invalid_condition():
    app=FastAPI()
    m.register_conditional_head(app,"/x",lambda _:ROW,name="x")
    client=TestClient(app)
    assert client.head("/x",headers=[("if-none-match",'"b"'),("if-none-match",'W/"a"')]).status_code==304
    assert client.head("/x",headers={"if-none-match":"bad"}).status_code==400

def test_metadata_bounds_and_date():
    for row in ({"size":2**63},{"size":1,"last_modified":"invalid"}):
        with pytest.raises(ValueError):m.head_metadata(row)

def test_sync_callback_is_offloaded():
    app=FastAPI();seen=[]
    @app.middleware("http")
    async def thread_capture(request,call_next):
        seen.append(threading.get_ident())
        return await call_next(request)
    def metadata(request):
        assert threading.get_ident()!=seen[0]
        return ROW
    m.register_head(app,"/x",metadata,name="x")
    assert TestClient(app).head("/x").status_code==200
