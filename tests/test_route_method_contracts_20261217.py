import pytest
from pyweb import http_method_policy_dependency as m
import asyncio
from types import SimpleNamespace

def test_normalize_methods():
    assert m.normalize_methods(["POST","GET"])==("GET","POST")

def test_allow_value():
    assert m.allow_value(["GET","HEAD"])=="GET, HEAD"

def test_method_allowed():
    assert not m.method_allowed("POST",["GET"])

def test_with_head():
    assert m.with_head(["GET"])==("GET","HEAD")

def test_intersect_methods():
    assert m.intersect_methods(["GET","POST"],["POST"])==("POST",)

def test_method_report():
    assert m.method_report("PUT",["GET"])["allowed"] is False

def test_require_safe_methods():
    assert asyncio.run(m.require_safe_methods()(SimpleNamespace(method="HEAD")))=="HEAD"

def test_require_with_head():
    assert asyncio.run(m.require_with_head("GET")(SimpleNamespace(method="HEAD")))=="HEAD"

def test_require_intersection():
    with pytest.raises(ValueError):m.require_intersection(["GET"],["POST"])

def test_method_policy():
    p=m.method_policy(["GET"],allow_head=True);assert asyncio.run(p["dependency"](SimpleNamespace(method="HEAD")))=="HEAD"
