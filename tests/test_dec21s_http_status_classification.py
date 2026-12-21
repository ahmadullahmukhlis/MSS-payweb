import pytest
from starlette.responses import Response
from pyweb import http_status_classification as s
def test_require():
    assert s.require_status(200,[200,201])==200
    with pytest.raises(ValueError): s.require_status(400,[200])
def test_groups(): assert s.status_groups([200,500,201])=={"success":(200,201),"server_error":(500,)}
def test_error(): assert s.status_error_rate([200,400,500])==2/3 and s.status_error_rate([200,400],server_only=True)==0
def test_success(): assert s.status_success_rate([200,500])==.5
def test_retry(): assert s.status_retry_method(503,"GET") and not s.status_retry_method(503,"POST")
def test_body():
    with pytest.raises(ValueError): s.status_body_contract(204,b"x")
def test_auth(): assert s.status_requires_authenticate(401)
def test_headers():
    assert s.status_header_contract(405,{"Allow":"GET"})
    with pytest.raises(ValueError): s.status_header_contract(401,{})
def test_report(): assert s.status_response_report(Response(status_code=200))["headers_valid"]
def test_plan(): assert s.status_retry_plan(503,"GET","10")==10 and s.status_retry_plan(503,"POST","10") is None
