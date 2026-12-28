import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import pagination_resource_contract as m

def test_unsafe_link_rejected_before_serialization():
    for url in ("javascript:alert(1)","//other.test/items","https://user:pass@host/items","/items#fragment"):
        with pytest.raises(ValueError):m.checked_resource([1],total=1,page=1,size=1,url=url,serialize=lambda _:pytest.fail("serialize"))

def test_inventory_must_contain_rows_not_mapping_or_text():
    for items in ("a",{"a":1},None):
        with pytest.raises(ValueError):m.checked_page_items(items,total=1,page=1,size=1)

def test_async_serializer_rejected_even_for_empty_page():
    async def serialize(row):return row
    with pytest.raises(TypeError):m.checked_resource([],total=0,page=1,size=1,url="/items",serialize=serialize)

def test_page_endpoint_not_found_and_private_errors():
    app=FastAPI();app.add_api_route("/items",m.page_endpoint(lambda u,o,s:(1,[]),lambda u,r:r,lambda u:True,lambda:1,url="/items"))
    c=TestClient(app)
    for query,status in (("?page=2",404),("?page=x",400)):
        response=c.get("/items"+query)
        assert response.status_code==status and response.headers["cache-control"]=="no-store"

def test_invalid_url_and_callback_preflight():
    with pytest.raises(ValueError):m.page_authorized_resource(lambda *_:pytest.fail("fetch"),lambda u,r:r,lambda _:True,1,page=1,size=1,url="//host/items")
    with pytest.raises(ValueError):m.page_resource_factory(size=1,url="javascript:x",serialize=lambda v:v)
