from pyweb import http_json_body_strict as m
from fastapi import HTTPException
from starlette.requests import Request
import asyncio
import pytest
def req(body,headers=None):
    async def receive(): return {'type':'http.request','body':body,'more_body':False}
    return Request({'type':'http','headers':headers if headers is not None else [(b'content-type',b'application/json')]},receive)

def test_validate_json_limit():
    assert m.validate_json_limit(1)==1

def test_decode_strict_json():
    assert m.decode_strict_json(b'{"x":1}')=={'x':1}

def test_json_content_type():
    assert m.json_content_type(req(b'{}'))=='application/json'

def test_read_json_bytes():
    assert asyncio.run(m.read_json_bytes(req(b'{}')))==b'{}'

def test_strict_json_value():
    assert asyncio.run(m.strict_json_value(req(b'[1]')))==[1]

def test_strict_json_object():
    assert asyncio.run(m.strict_json_object(req(b'{}')))=={}

def test_strict_json_array():
    assert asyncio.run(m.strict_json_array(req(b'[1]'),max_items=1))==[1]

def test_json_object_contract():
    assert m.json_object_contract({'id':1},required=['id'],allowed=['id'])=={'id':1}

def test_strict_json_fields():
    assert asyncio.run(m.strict_json_fields(req(b'{"id":1}'),required=['id']))=={'id':1}

def test_strict_json_dependency():
    assert callable(m.strict_json_dependency())

def test_overflow_rejected():
    with pytest.raises(ValueError): m.decode_strict_json(b'1e999')
def test_duplicate_type():
    with pytest.raises(HTTPException) as exc: asyncio.run(m.strict_json_value(req(b'{}',[(b'content-type',b'application/json')]*2)))
    assert exc.value.status_code==415
