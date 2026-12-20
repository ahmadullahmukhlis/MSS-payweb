import pytest
from pyweb import resource_responses as m
from pyweb.resources import Resource
class Demo(Resource):
    pass

def responses():
    return m.ResourceResponse(Demo)

def test_problem():
    assert responses().problem(422,"Invalid").media_type=="application/problem+json"

def test_with_warning():
    assert responses().with_warning({"data":1},"check")["meta"]["warnings"]==["check"]

def test_with_request_id():
    assert responses().with_request_id({},"a"*32)["meta"]["request_id"]=="a"*32

def test_with_total():
    assert responses().with_total({},7)=={"meta":{"total":7}}

def test_with_version():
    assert responses().with_version({},"v2")["meta"]["version"]=="v2"

def test_no_content():
    assert responses().no_content({"X-Trace":"x"}).body==b""

def test_not_modified():
    assert responses().not_modified('"abc"').status_code==304

def test_retry_later():
    assert responses().retry_later(30).headers["retry-after"]=="30"

def test_cached_payload():
    assert responses().cached_payload({"data":1},60).headers["cache-control"]=="private, max-age=60"

def test_vary_payload():
    assert responses().vary_payload({},"Accept","Accept-Language").headers["vary"]=="accept, accept-language"
