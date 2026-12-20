import pytest
import httpx
from pyweb.testing_response_privacy_inventory import assert_private_responses
def response(body=b'ok',headers=None): return httpx.Response(200,content=body,headers=headers)

def test_safe_response():
    assert assert_private_responses([response()],['marker'])==1

def test_multiple():
    assert assert_private_responses([response(),response()],['marker'])==2

def test_body_leak():
    with pytest.raises(AssertionError): assert_private_responses([response(b'marker')],['marker'])

def test_header_leak():
    with pytest.raises(AssertionError): assert_private_responses([response(headers={'X-Test':'marker'})],['marker'])

def test_second_response():
    with pytest.raises(AssertionError): assert_private_responses([response(),response(b'marker')],['marker'])

def test_duplicate_headers():
    with pytest.raises(AssertionError): assert_private_responses([response(headers=[('set-cookie','safe=1'),('set-cookie','marker=2')])],['marker'])

def test_empty_markers():
    with pytest.raises(ValueError): assert_private_responses([response()],[])

def test_scalar_marker():
    with pytest.raises(ValueError): assert_private_responses([response()],'marker')

def test_body_budget():
    with pytest.raises(ValueError): assert_private_responses([response(b'abc')],['marker'],max_body_bytes=2)

def test_response_budget():
    with pytest.raises(ValueError): assert_private_responses([response(),response()],['marker'],maximum=1)
