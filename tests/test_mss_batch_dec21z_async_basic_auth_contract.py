import asyncio
import pytest
from pyweb import http_basic_challenge as m
from fastapi import HTTPException
value=m.basic_credentials_header('alice','secret')
async def verify(u,p): return (u,p)==('alice','secret')

def test_basic_parse_optional():
    assert m.basic_parse_optional('bad') is None

def test_basic_require_single_header():
    assert m.basic_require_single_header([value],realm='app')==('alice','secret')

def test_async_basic_verify():
    assert asyncio.run(m.async_basic_verify(value,verify))

def test_async_basic_authenticate():
    assert asyncio.run(m.async_basic_authenticate(value,verify,realm='app'))=='alice'

def test_async_basic_dependency():
    assert callable(m.async_basic_dependency(verify,realm='app'))

def test_basic_authenticate_headers():
    assert m.basic_authenticate_headers([value],lambda u,p:True,realm='app')=='alice'

def test_async_basic_authenticate_headers():
    assert asyncio.run(m.async_basic_authenticate_headers([value],verify,realm='app'))=='alice'

def test_basic_require_permission():
    assert m.basic_require_permission('alice',lambda u:u=='alice')=='alice'

def test_async_basic_require_permission():
    assert asyncio.run(m.async_basic_require_permission('alice',lambda u:True))=='alice'

def test_async_basic_authorized_dependency():
    assert callable(m.async_basic_authorized_dependency(verify,lambda u:True,realm='app'))

def test_duplicate_rejected():
    with pytest.raises(HTTPException) as exc:
        m.basic_require_single_header([value,value],realm='app')
    assert exc.value.status_code==401

def test_permission_rejected():
    with pytest.raises(HTTPException) as exc:
        asyncio.run(m.async_basic_require_permission('alice',lambda u:False))
    assert exc.value.status_code==403
