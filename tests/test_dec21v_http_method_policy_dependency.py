import asyncio
import pytest
from types import SimpleNamespace
from pyweb.http_method_policy_dependency import *
def test_union(): assert method_union(["GET"],["POST"])==("GET","POST")
def test_difference(): assert method_difference(["GET","POST"],["POST"])==("GET",)
def test_safe(): assert not method_is_safe("DELETE")
def test_idempotent(): assert method_is_idempotent("PUT") and not method_is_idempotent("POST")
def test_subset():
    with pytest.raises(ValueError): method_require_subset(["POST"],["GET"])
def test_table(): assert method_policy_table({"/a":["POST","GET"]})=={"/a":("GET","POST")}
def test_route():
    with pytest.raises(KeyError): method_route_policy({"/a":["GET"]},"/b")
def test_dep(): assert asyncio.run(method_route_dependency({"/a":["GET"]},"/a")(SimpleNamespace(method="GET")))=="GET"
def test_report(): assert method_route_report({},"/x","GET")["known"] is False
def test_conflict(): assert method_policy_conflicts({"/a":["POST"]},["GET"])=={"/a":("POST",)}
