import pytest
from pyweb import http_no_store_dependency as m
import asyncio
from fastapi import Response

def test_no_store_headers():
    assert m.no_store_headers()["Cache-Control"]=="private, no-store"

def test_apply_no_store():
    r=Response(headers={"Expires":"tomorrow"});assert "expires" not in m.apply_no_store_without_expiry(r).headers

def test_is_no_store():
    assert m.is_no_store(Response(headers={"Cache-Control":"private, no-store"}).headers)

def test_require_no_store():
    with pytest.raises(ValueError):m.require_no_store(Response())

def test_strip_cache_validators():
    assert "etag" not in m.strip_cache_validators(Response(headers={"ETag":'"x"'})).headers

def test_private_response():
    assert m.is_no_store(m.private_response(Response()).headers)

def test_no_store_json():
    assert m.no_store_json({"a":1}).body==b'{"a":1}'

def test_no_store_redirect():
    assert m.no_store_redirect("/home").status_code==303

def test_rewrite_headers():
    assert (b"etag",b"x") not in m.rewrite_headers([(b"etag",b"x")])

def test_NoStoreMiddleware():
    seen=[]
    async def app(s,r,send):await send({"type":"http.response.start","status":200,"headers":[]})
    async def send(message):seen.append(message)
    asyncio.run(m.NoStoreMiddleware(app,predicate=lambda s:True)({"type":"http"},None,send))
    assert (b"cache-control",b"private, no-store") in seen[0]["headers"]
