import asyncio
import pytest
from pyweb import http_bearer_token_parser as m
from fastapi import HTTPException
async def resolve(token): return {'id':1} if token=='abc' else None

def test_bearer_parse_optional():
    assert m.bearer_parse_optional('Bearer abc')=='abc'

def test_bearer_require_single_header():
    assert m.bearer_require_single_header(['Bearer abc'],realm='api')=='abc'

def test_async_bearer_identity():
    assert asyncio.run(m.async_bearer_identity('Bearer abc',resolve))=={'id':1}

def test_async_bearer_authenticate():
    assert asyncio.run(m.async_bearer_authenticate('Bearer abc',resolve,realm='api'))=={'id':1}

def test_bearer_authenticate_headers():
    assert m.bearer_authenticate_headers(['Bearer abc'],lambda t:t,realm='api')=='abc'

def test_async_bearer_authenticate_headers():
    assert asyncio.run(m.async_bearer_authenticate_headers(['Bearer abc'],resolve,realm='api'))=={'id':1}

def test_async_bearer_dependency():
    assert callable(m.async_bearer_dependency(resolve,realm='api'))

def test_bearer_require_permission():
    assert m.bearer_require_permission(1,lambda v:v==1)==1

def test_async_bearer_require_permission():
    assert asyncio.run(m.async_bearer_require_permission(1,lambda v:True))==1

def test_async_bearer_authorized_dependency():
    assert callable(m.async_bearer_authorized_dependency(resolve,lambda i:True,realm='api'))

def test_invalid_token():
    with pytest.raises(HTTPException) as exc:
        asyncio.run(m.async_bearer_authenticate('Bearer unknown',resolve,realm='api'))
    assert exc.value.status_code==401
