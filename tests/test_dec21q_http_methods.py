import pytest
from pyweb import http_methods as h
def test_head(): assert h.with_implicit_head(["get","post"])==("GET","HEAD","POST")
def test_safe(): assert h.safe_methods(["get","post","options"])==("GET","OPTIONS")
def test_idempotent(): assert h.idempotent_methods(["put","post","delete"])==("PUT","DELETE")
def test_diff(): assert h.method_difference(["get","put"],["GET"])==("PUT",)
def test_intersection(): assert h.method_intersection(["get","put"],["GET"])==("GET",)
def test_require():
    assert h.require_allowed_method("head",["get"],implicit_head=True)=="HEAD"
    with pytest.raises(ValueError): h.require_allowed_method("head",["get"])
def test_report(): assert h.method_policy_report("post",["get"])=={"method":"POST","allowed":False,"safe":False,"idempotent":False,"allow":"GET"}
def test_redirect(): assert h.redirect_method("post",303)=="GET" and h.redirect_method("post",307)=="POST" and h.redirect_method("head",303)=="HEAD"
def test_body():
    assert h.response_body_required_empty("GET",200,b"x")==b"x"
    with pytest.raises(ValueError): h.response_body_required_empty("HEAD",200,b"x")
def test_allow(): assert h.route_allow_header(["GET"],include_options=True)=="GET, HEAD, OPTIONS"
