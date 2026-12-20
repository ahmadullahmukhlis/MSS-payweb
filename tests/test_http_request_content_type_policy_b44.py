import pytest
import asyncio
from starlette.requests import Request
from fastapi import HTTPException
from pyweb.http_request_content_type_policy import require_media_types
def run(values,allowed=('application/json',)):
    r=Request({'type':'http','headers':[(b'content-type',v.encode()) for v in values]})
    return asyncio.run(require_media_types(*allowed)(r))
def reject(values):
    with pytest.raises(HTTPException) as e: run(values)
    assert e.value.status_code==415

def test_json():
    assert run(['application/json'])=='application/json'

def test_case_normalization():
    assert run(['Application/JSON'])=='application/json'

def test_parameters():
    assert run(['application/json; charset=utf-8'])=='application/json'

def test_vendor_type():
    assert run(['application/vnd.example+json'],('application/vnd.example+json',))=='application/vnd.example+json'

def test_missing():
    reject([])

def test_duplicates():
    reject(['application/json','application/json'])

def test_comma_combined():
    reject(['application/json, application/json'])

def test_unsupported():
    reject(['text/plain'])

def test_wildcard_policy():
    with pytest.raises(ValueError): require_media_types('application/*')

def test_control_header():
    reject(['application/json; a=\n'])
