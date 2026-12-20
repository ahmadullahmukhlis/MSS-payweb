import pytest
import asyncio
from fastapi import Request,HTTPException
from pyweb.security_fetch_metadata_guard import metadata_guard,fetch_metadata_guard
def run(values=(),method='POST',**kw):
    request=Request({'type':'http','method':method,'headers':[(b'sec-fetch-site',v) for v in values]})
    asyncio.run(metadata_guard(**kw)(request))
def deny(values=(),**kw):
    with pytest.raises(HTTPException) as e:run(values,**kw)
    assert e.value.status_code==403

def test_contract_1():
    run()

def test_contract_2():
    run([b'same-origin'])

def test_contract_3():
    run([b'same-site'])

def test_contract_4():
    run([b'none'])

def test_contract_5():
    deny([b'cross-site'])

def test_contract_6():
    deny([b'same-origin',b'same-origin'])

def test_contract_7():
    deny(require_header=True)

def test_contract_8():
    deny([b'same-site'],allow_same_site=False)

def test_contract_9():
    deny([b'none'],allow_none=False)

def test_contract_10():
    run([b'cross-site'],method='GET',require_header=True)
