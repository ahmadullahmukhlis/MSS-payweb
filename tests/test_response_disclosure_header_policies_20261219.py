import pytest
from pyweb import security_protected_response_header_stripping as m
import asyncio

def test_validate_header_names():
    with pytest.raises(ValueError):m.validate_header_names(["x:bad"])

def test_disclosure_names():
    assert "server" in m.disclosure_names()

def test_present_headers():
    assert m.present_headers([(b"Server",b"test")],["server"])==("server",)

def test_strip_headers():
    assert m.strip_headers([(b"server",b"x"),(b"set-cookie",b"a=b")],["server"])==[(b"set-cookie",b"a=b")]

def test_header_strip_report():
    assert m.header_strip_report([(b"server",b"x")]*2,["server"])["removed"]==2

def test_require_absent():
    with pytest.raises(AssertionError):m.require_absent([(b"server",b"x")],["server"])

def test_rewrite_header_start():
    assert m.rewrite_header_start({"type":"http.response.body"},["server"])=={"type":"http.response.body"}

def test_validate_disclosure_policy():
    with pytest.raises(ValueError):m.validate_disclosure_policy(["set-cookie"])

def test_StrictServerHeaderPolicy():
    seen=[]
    async def app(scope,receive,send):await send({"type":"http.response.start","headers":[(b"server",b"x"),(b"set-cookie",b"a=b")]})
    async def send(message):seen.append(message)
    asyncio.run(m.StrictServerHeaderPolicy(app)({"type":"http"},None,send))
    assert seen[0]["headers"]==[(b"set-cookie",b"a=b")]

def test_install_disclosure_policy():
    from fastapi import FastAPI
    a=FastAPI();assert m.install_disclosure_policy(a) is a
