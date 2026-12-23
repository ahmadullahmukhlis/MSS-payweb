import httpx
import pytest
from pyweb.test_response import TestResponse

def test_fluent_response_contract():
    response=TestResponse(httpx.Response(200,json={"id":1,"null":None,"data":[1,2]},headers={"Cache-Control":"private, max-age=10","Vary":"Accept, Accept-Language"}))
    assert response.assert_json_type("/id",int) is response
    assert response.assert_json_subset({"id":1}) is response
    assert response.assert_json_null("/null").assert_json_nonnull("/id") is response
    assert response.assert_json_items("/data",[1,2]) is response
    assert response.assert_header_once("cache-control").assert_cache_directive("max-age","10").assert_vary("accept") is response
    body=TestResponse(httpx.Response(200,content=b"hello"))
    assert body.assert_bytes(b"hello") is body
    error=TestResponse(httpx.Response(400,json={"status":400,"title":"Bad Request"},headers={"Content-Type":"application/problem+json"}))
    assert error.assert_problem(400,title="Bad Request") is error
    with pytest.raises(AssertionError): response.assert_json_type("/id",bool)
    with pytest.raises(AssertionError): response.assert_json_subset({"id":True})
    with pytest.raises(AssertionError): error.assert_problem(400,title="Wrong")
    with pytest.raises(AssertionError): response.assert_vary("Origin")
