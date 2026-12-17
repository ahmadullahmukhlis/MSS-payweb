import pytest
from pyweb import http_security_headers_policy as m
import asyncio

def test_validate_header_value():
    with pytest.raises(ValueError):m.validate_header_value("x\r\ny")

def test_hsts_value():
    assert m.hsts_value(100,include_subdomains=True)=="max-age=100; includeSubDomains"

def test_csp_value():
    assert m.csp_value({"default-src":["'none'"],"frame-ancestors":["'none'"]})=="default-src 'none'; frame-ancestors 'none'"

def test_referrer_value():
    with pytest.raises(ValueError):m.referrer_value("unsafe-url")

def test_frame_value():
    assert m.frame_value("DENY")=="DENY"

def test_build_headers():
    assert m.build_headers(hsts={"max_age":1})[b"strict-transport-security"]==b"max-age=1"

def test_merge_security_headers():
    assert m.merge_security_headers([(b"X-Frame-Options",b"ALLOW")],{b"x-frame-options":b"DENY"})==[(b"x-frame-options",b"DENY")]

def test_header_mismatches():
    assert m.header_mismatches([],m.build_headers())

def test_require_headers():
    p=m.build_headers();assert m.require_headers(list(p.items()),p)==list(p.items())

def test_ConfiguredSecurityHeaders():
    seen=[]
    async def app(s,r,send):await send({"type":"http.response.start","headers":[],"status":200})
    async def send(msg):seen.append(msg)
    asyncio.run(m.ConfiguredSecurityHeaders(app,frame="SAMEORIGIN")({"type":"http"},None,send))
    assert (b"x-frame-options",b"SAMEORIGIN") in seen[0]["headers"]
