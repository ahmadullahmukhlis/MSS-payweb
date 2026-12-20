import pytest
import asyncio
from fastapi import Request,HTTPException
from pyweb.security_cookie_duplicate_guard import cookie_guard
def run(headers,**kw):
    request=Request({'type':'http','headers':[(b'cookie',v) for v in headers]})
    asyncio.run(cookie_guard('session',**kw)(request))
def rejected(headers,**kw):
    with pytest.raises(HTTPException) as e:run(headers,**kw)
    assert e.value.status_code==400

def test_contract_1():
    run([])

def test_contract_2():
    run([b'session=abc'])

def test_contract_3():
    rejected([b'session=a; session=b'])

def test_contract_4():
    rejected([b'session=a',b'session=b'])

def test_contract_5():
    run([b'other=a; other=b'])

def test_contract_6():
    rejected([b'session =a'])

def test_contract_7():
    run([b'Session=a; session=b'])

def test_contract_8():
    run([b'session=a'],max_cookie_bytes=9)

def test_contract_9():
    rejected([b'session=a'],max_cookie_bytes=8)

def test_contract_10():
    with pytest.raises(ValueError):cookie_guard('bad name')
