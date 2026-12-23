from pyweb.http_method_override import *
import asyncio
import pytest
async def middleware_test():
    result=[]
    async def app(scope,receive,send): result.append(scope["method"])
    await override_middleware(app,lambda *a:True,enabled=True)({"type":"http","method":"POST","headers":[(b"x-http-method-override",b"PATCH")]},None,None)
    return result[0]

def test_override_header_values():
    assert override_header_values([(b"X-HTTP-Method-Override",b"PATCH")])==(b"PATCH",)

def test_override_allowed_methods():
    assert override_allowed_methods(["PATCH"])=={"PATCH"}

def test_override_resolve_scope():
    assert override_resolve_scope({"type":"http","method":"POST","headers":[(b"x-http-method-override",b"PATCH")]},enabled=True)["method"]=="PATCH"

def test_override_requested():
    assert override_requested({"type":"http","headers":[(b"x-http-method-override",b"PUT")]})

def test_override_effective_method():
    assert override_effective_method({"type":"http","method":"GET"})=="GET"

def test_override_strip():
    assert not override_requested(override_strip({"type":"http","headers":[(b"x-http-method-override",b"PUT")]}))

def test_override_authorized_scope():
    assert override_authorized_scope({"type":"http","method":"POST"},lambda *a:True)["method"]=="POST"

def test_override_policy_report():
    assert override_policy_report({"type":"http","method":"GET"})["changed"] is False

def test_override_middleware():
    assert asyncio.run(middleware_test())=="PATCH"

def test_override_reject_scope():
    assert override_reject_scope({"type":"http","method":"GET"})["method"]=="GET"
