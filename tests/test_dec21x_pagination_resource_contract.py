import pytest
from pyweb.pagination_resource_contract import *
def fetch(user,offset,size):return 1,[{"id":user}]
def serialize(user,row):return row
def allow(user):return True
def test_parse():
    with pytest.raises(ValueError):page_parse_integer(True,default=1,maximum=10)
def test_query():assert page_query_options({"page":"2"})=={"page":2,"size":20}
def test_offset():assert page_offset(2,10)==10
def test_fetch():assert page_scoped_fetch(fetch,1,page=1,size=10)==(1,({"id":1},))
def test_serialize():assert page_scoped_serialize([1],2,lambda u,r:u+r)==(3,)
def test_auth():
    with pytest.raises(PermissionError):page_authorized_resource(fetch,serialize,lambda _:False,1,page=1,size=10,url="/items")
def test_response():assert page_scoped_response(fetch,serialize,allow,1,page=1,size=10,url="/items").headers["cache-control"]=="no-store"
def test_endpoint():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI();app.add_api_route("/items",page_endpoint(fetch,serialize,allow,lambda:1,url="/items"))
    assert TestClient(app).get("/items?page=bad").status_code==400
def test_install():
    from fastapi import FastAPI
    app=FastAPI();page_install_route(app,"/items",fetch,serialize,allow,lambda:1,url="/items")
    assert any(r.path=="/items" for r in app.routes)
def test_report():assert page_request_report({"page":"2","size":"3"})["offset"]==3
