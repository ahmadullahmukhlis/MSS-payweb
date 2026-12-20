import pytest
from pyweb import http_request_content_type_policy as m
import asyncio
from starlette.requests import Request
def request(value):
    return Request({"type":"http","headers":[(b"content-type",value.encode())]})

def test_normalize_media_type():
    assert m.normalize_media_type("Application/JSON")=="application/json"

def test_parse_content_type():
    assert m.parse_content_type('text/plain; charset="UTF-8"')==("text/plain",{"charset":"UTF-8"})

def test_content_type_from_request():
    assert m.content_type_from_request(request("application/json"))==("application/json",{})

def test_is_json_media_type():
    assert m.is_json_media_type("application/problem+json")

def test_require_strict_media_types():
    assert asyncio.run(m.require_strict_media_types("application/json")(request("application/json")))=="application/json"

def test_require_json_media():
    assert asyncio.run(m.require_json_media(allow_suffix=True)(request("application/problem+json")))=="application/problem+json"

def test_require_charset():
    assert asyncio.run(m.require_charset("utf-8")(request("text/plain; charset=UTF-8")))=="utf-8"

def test_require_form_media():
    assert asyncio.run(m.require_form_media()(request("application/x-www-form-urlencoded")))=="application/x-www-form-urlencoded"

def test_require_multipart_boundary():
    assert asyncio.run(m.require_multipart_boundary()(request("multipart/form-data; boundary=abc")))=="abc"

def test_require_parameter_policy():
    assert asyncio.run(m.require_parameter_policy(required=["charset"],allowed=["charset"])(request("text/plain; charset=utf-8")))=={"charset":"utf-8"}
