import pytest
from pyweb import inertia_response_protocol_vary as m
import asyncio
def base():return [(b"vary",b"Accept-Encoding, X-Inertia"),(b"x-test",b"1")]

def test_vary_tokens():
    assert m.vary_tokens(base())=={b"accept-encoding",b"x-inertia"}

def test_required_vary():
    assert b"x-inertia" in m.required_vary()

def test_missing_vary():
    assert m.missing_vary([(b"vary",b"*")])==()

def test_has_complete_vary():
    assert not m.has_complete_vary(base())

def test_merge_vary():
    assert m.has_complete_vary(m.merge_vary(base()))

def test_normalize_inertia_vary():
    assert m.normalize_inertia_vary([(b"vary",b"Accept")])==[(b"vary",b"Accept")]

def test_vary_report():
    assert m.vary_report(base())["missing"]

def test_require_complete_vary():
    with pytest.raises(AssertionError):m.require_complete_vary(base())

def test_rewrite_response_start():
    assert m.has_complete_vary(m.rewrite_response_start({"type":"http.response.start","headers":base()})["headers"])

def test_StrictInertiaVary():
    seen=[]
    async def app(scope,receive,send):await send({"type":"http.response.start","headers":base(),"status":200})
    async def send(message):seen.append(message)
    asyncio.run(m.StrictInertiaVary(app)({"type":"http"},None,send))
    assert m.has_complete_vary(seen[0]["headers"])
