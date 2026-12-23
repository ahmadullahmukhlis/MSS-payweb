from pyweb.reactive_component_route_origin import *
import pytest
from types import SimpleNamespace
def router_test():
    from fastapi import APIRouter
    class C:
        def router(self,user): return APIRouter()
    return isinstance(protected_router_origins(C(),lambda:None,origins=["https://a.com"]),APIRouter)

def test_canonical_origin():
    assert canonical_origin("https://EXAMPLE.com:443")=="https://example.com"

def test_origin_allowlist():
    assert origin_allowlist(["https://example.com"])=={"https://example.com"}

def test_origin_header():
    assert origin_header({"headers":[(b"origin",b"https://example.com")]})=="https://example.com"

def test_origin_admitted():
    assert not origin_admitted("POST",{},["https://example.com"])

def test_origin_require():
    assert origin_require("GET",{},["https://example.com"])

def test_origin_dependency():
    assert callable(origin_dependency(["https://example.com"]))

def test_protected_router_origins():
    assert router_test()

def test_origin_policy_report():
    assert origin_policy_report("POST",{},["https://example.com"])["admitted"] is False

def test_origin_policy_intersection():
    assert origin_policy_intersection(["https://a.com"],["https://a.com","https://b.com"])==("https://a.com",)

def test_origin_policy_difference():
    assert origin_policy_difference(["https://a.com"],["https://b.com"])["added"]==("https://b.com",)
