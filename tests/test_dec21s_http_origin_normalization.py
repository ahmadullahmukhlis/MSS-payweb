import pytest
from starlette.responses import Response
from pyweb import http_origin_normalization as o
A="https://example.com";B="https://other.example"
def test_inventory(): assert o.origin_inventory([A,A+":443"])==(A,)
def test_equals(): assert o.origin_equals(A,A+":443")
def test_allowed(): assert o.origin_is_allowed(A,[A]) and not o.origin_is_allowed(B,[A])
def test_require():
    with pytest.raises(PermissionError): o.require_origin(B,[A])
def test_headers():
    assert o.origin_from_headers([A])==A
    with pytest.raises(ValueError): o.origin_from_headers([A,B])
def test_scope(): assert o.origin_from_scope({"headers":[(b"origin",A.encode())]})==A
def test_intersection(): assert o.origin_intersection([A,B],[B])==(B,)
def test_difference(): assert o.origin_difference([A,B],[B])==(A,)
def test_cors(): assert o.cors_origin_headers(A,[A],credentials=True)["Access-Control-Allow-Credentials"]=="true"
def test_apply(): assert o.apply_cors_origin(Response(headers={"Vary":"Accept"}),A,[A]).headers["vary"]=="Accept, Origin"
