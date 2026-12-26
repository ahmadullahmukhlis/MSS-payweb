from types import SimpleNamespace
import pytest
from pyweb.http_allow_header import allow_inventory_diff,allow_inventory_require,allow_route_release_report

def test_nested_contract():
    routes=[SimpleNamespace(path="/api",methods=None,routes=[
        SimpleNamespace(path="/v1",methods=None,routes=[
            SimpleNamespace(path="/users",methods={"GET","POST"})])])]
    expected={"/api/v1/users":["GET","POST"]}
    assert allow_inventory_diff(routes,expected)["missing"]==("/api/v1/users",)
    assert allow_inventory_require(routes,expected,include_mounts=True)
    assert allow_route_release_report(routes,expected,include_mounts=True)["ready"]
    assert not allow_route_release_report(routes,{"/api/v1/users":["GET"]},include_mounts=True)["ready"]
    with pytest.raises(RuntimeError):
        allow_inventory_require(routes,expected)
