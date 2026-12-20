import pytest
import asyncio
from itertools import repeat
from fastapi import Request,HTTPException
from pyweb.security_origin_csrf_check import origin_guard
def run(values,method='POST',**kw):
    req=Request({'type':'http','method':method,'headers':[(b'origin',v) for v in values]})
    asyncio.run(origin_guard(['https://example.test'],**kw)(req))
def deny(values):
    with pytest.raises(HTTPException) as e:run(values)
    assert e.value.status_code==403

def test_contract_1():
    run([b'https://example.test'])

def test_contract_2():
    run([b'https://EXAMPLE.test:443'])

def test_contract_3():
    deny([])

def test_contract_4():
    deny([b'https://example.test']*2)

def test_contract_5():
    deny([b'https://example.test:0'])

def test_contract_6():
    deny([b'https://example.test?'])

def test_contract_7():
    deny([b'https://%65xample.test'])

def test_contract_8():
    run([],method='GET')

def test_contract_9():
    with pytest.raises(ValueError):origin_guard(['http://localhost'],allow_http=False)

def test_contract_10():
    with pytest.raises(ValueError):origin_guard(repeat('https://example.test'))
