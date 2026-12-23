import pytest
import httpx
from fastapi import HTTPException
from pyweb import scout_search_errors as m
def fail(error):
    def call():raise error
    return call

def test_provider_failure():
    assert m.provider_failure(httpx.ReadTimeout('secret'))['retryable']

def test_safe_failure_response():
    assert m.safe_failure_response(PermissionError('private')).detail=='Search denied'

def test_provider_attempt():
    assert m.provider_attempt(lambda:3)=={'ok':True,'value':3}

def test_provider_attempt_async():
    import asyncio
    async def f():return 2
    assert asyncio.run(m.provider_attempt_async(f))['value']==2

def test_fallback_operations():
    with pytest.raises(ValueError):m.fallback_operations([])

def test_search_fallback():
    assert m.search_fallback([fail(httpx.ReadTimeout('x')),lambda:'ok'])=='ok'

def test_search_fallback_async():
    import asyncio
    async def bad():raise httpx.ReadTimeout('x')
    async def good():return 'ok'
    assert asyncio.run(m.search_fallback_async([bad,good]))=='ok'

def test_search_error_document():
    assert 'secret' not in str(m.search_error_document(ValueError('secret')))

def test_search_fallback_report():
    assert len(m.search_fallback_report([fail(PermissionError()),lambda:1])['failures'])==1

def test_require_search_result():
    with pytest.raises(HTTPException) as e:m.require_search_result(m.search_fallback_report([fail(PermissionError())]))
    assert e.value.status_code==403
