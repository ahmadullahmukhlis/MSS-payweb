from pyweb.http_security_headers import *
import asyncio
from starlette.responses import Response
async def middleware_test():
    seen=[]
    async def app(scope,receive,send): await send({"type":"http.response.start","status":200,"headers":[]})
    async def send(msg): seen.append(msg)
    await header_policy_middleware(app,{"X-Test":"a"})({"type":"http"},None,send)
    return (b"x-test",b"a") in seen[0]["headers"]

def test_header_profile():
    assert header_profile(https=True)["Strict-Transport-Security"]=="max-age=31536000"

def test_header_policy_validate():
    assert header_policy_validate({"X-Test":"yes"})=={"x-test":"yes"}

def test_header_policy_overlay():
    assert header_policy_overlay({"X-Test":"a"},{"x-test":"b"})=={"x-test":"b"}

def test_header_policy_missing():
    assert header_policy_missing(Response().headers,{"X-Test":"a"})==("x-test",)

def test_header_policy_require():
    assert header_policy_require(Response(headers={"X-Test":"a"}).headers,{"X-Test":"a"})

def test_header_policy_apply():
    assert header_policy_apply(Response(),{"X-Test":"a"}).headers["x-test"]=="a"

def test_header_policy_asgi():
    assert header_policy_asgi([(b"x-test",b"old")],{"X-Test":"new"})==[(b"x-test",b"new")]

def test_header_policy_middleware():
    assert asyncio.run(middleware_test())

def test_header_policy_report():
    assert header_policy_report(Response().headers,{"X-Test":"a"})["ready"] is False

def test_header_policy_diff():
    assert header_policy_diff({"X-Test":"a"},{"X-Test":"b"})["changed"]==("x-test",)
