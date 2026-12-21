import httpx
import pytest
from pyweb.test_response import TestResponse
def sample(): return TestResponse(httpx.Response(200,json={'data':[{'id':1}]}))
def test_status(): sample().assert_status(200)
def test_successful(): sample().assert_successful()
def test_redirect(): TestResponse(httpx.Response(302,headers={'Location':'/login'})).assert_redirect('/login')
def test_header(): sample().assert_header('content-type','application/json')
def test_header_missing(): sample().assert_header_missing('x-secret')
def test_json(): sample().assert_json({'data':[{'id':1}]})
def test_json_path(): sample().assert_json_path('/data/0/id',1)
def test_json_missing_path(): sample().assert_json_missing_path('/secret')
def test_json_count(): sample().assert_json_count(1,'/data')
def test_no_content(): TestResponse(httpx.Response(204)).assert_no_content()
def test_assertion_failure():
    with pytest.raises(AssertionError): sample().assert_json_path('/data/0/id',True)
