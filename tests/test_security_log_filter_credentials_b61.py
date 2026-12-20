import pytest
import logging
from pyweb.security_log_filter_credentials import CredentialFilter
def run(message,*args,**kw):
    record=logging.LogRecord('test',20,'',1,message,args,None)
    assert CredentialFilter(**kw).filter(record)
    return record.getMessage()

def test_contract_1():
    assert run('Authorization: Bearer %s','synthetic')=='Authorization: Bearer [REDACTED]'

def test_contract_2():
    assert run('bearer abc')=='Bearer [REDACTED]'

def test_contract_3():
    assert run('Basic dGVzdA==')=='Basic dGVzdA=='

def test_contract_4():
    assert run('Basic dGVzdA==',redact_basic=True)=='Basic [REDACTED]'

def test_contract_5():
    assert run('Cookie: id=synthetic',redact_cookies=True)=='Cookie: [REDACTED]'

def test_contract_6():
    assert run('Set-Cookie: id=synthetic; Secure',redact_cookies=True)=='Set-Cookie: [REDACTED]'

def test_contract_7():
    assert run('Cookie: id=synthetic')=='Cookie: id=synthetic'

def test_contract_8():
    assert run('ok %s','message',redact_basic=True,redact_cookies=True)=='ok message'

def test_contract_9():
    assert run('Cookie: a=1'+chr(10)+'status=ok',redact_cookies=True)=='Cookie: [REDACTED]'+chr(10)+'status=ok'

def test_contract_10():
    with pytest.raises(ValueError):CredentialFilter(redact_basic=1)
