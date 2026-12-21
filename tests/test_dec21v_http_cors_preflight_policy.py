import pytest
from pyweb import http_cors_preflight_policy as c
A="https://example.com"
def policy(): return c.CorsPolicyProvider([A],methods=["GET","POST"],headers=["X-Test"])
def test_document(): assert c.cors_policy_document(policy())["origins"]==(A,)
def test_from(): assert c.cors_policy_document(c.cors_policy_from_document(c.cors_policy_document(policy())))==c.cors_policy_document(policy())
def test_origin(): assert not c.cors_origin_allowed(policy(),"https://other.example")
def test_method(): assert c.cors_method_allowed(policy(),"GET") and not c.cors_method_allowed(policy(),"DELETE")
def test_headers(): assert c.cors_header_names(["X-Test","x-test"])==("x-test",)
def test_allowed(): assert c.cors_headers_allowed(policy(),["X-Test","Accept"])
def test_report(): assert c.cors_preflight_report(policy(),A,"POST",["X-Test"])["allowed"]
def test_require():
    with pytest.raises(PermissionError): c.cors_require_preflight(policy(),A,"DELETE")
def test_restrict(): assert c.cors_policy_document(c.cors_policy_restrict(policy(),origins=[A],methods=["GET"],headers=[]))["methods"]==("GET",)
def test_changes(): assert "methods" in c.cors_policy_changes(policy(),c.CorsPolicyProvider([A]))
