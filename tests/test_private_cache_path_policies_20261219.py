import pytest
from pyweb import security_cache_sensitive_paths as m
from starlette.responses import Response

def test_validate_prefix():
    with pytest.raises(ValueError):m.validate_prefix("/a/../b")

def test_normalize_prefixes():
    assert m.normalize_prefixes(["/b","/a","/a"])==("/a","/b")

def test_matching_prefixes():
    assert m.matching_prefixes("/abc",["/a"])==()

def test_is_sensitive():
    assert m.is_sensitive("/a/b",["/a"])

def test_private_headers():
    assert m.private_headers([(b"etag",b"x")])==[(b"cache-control",b"private, no-store")]

def test_protect_start():
    assert m.protect_start({"type":"http.response.body"})=={"type":"http.response.body"}

def test_cache_report():
    assert m.cache_report(m.private_headers([]))["private_no_store"]

def test_require_private_headers():
    with pytest.raises(AssertionError):m.require_private_headers([(b"cache-control",b"public")])

def test_StrictSensitiveCachePolicy():
    import asyncio
    seen=[]
    async def app(scope,receive,send):await send({"type":"http.response.start","headers":[(b"etag",b"x")]})
    async def send(message):seen.append(message)
    asyncio.run(m.StrictSensitiveCachePolicy(app,paths=["/a"])({"type":"http","path":"/a"},None,send))
    assert m.require_private_headers(seen[0]["headers"])["private_no_store"]

def test_install_private_cache():
    from fastapi import FastAPI
    a=FastAPI();assert m.install_private_cache(a,["/a"]) is a
