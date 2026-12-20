import pytest
from pyweb.validation import Validator,ValidationError
def rule(name,good,bad):
    v=Validator({'value':[name]})
    assert v.validate({'value':good})['value']==good
    with pytest.raises(ValidationError):v.validate({'value':bad})

def test_contract_1():
    rule('base64_canonical','YQ==','YR==')

def test_contract_2():
    rule('base64url_canonical','YQ','YR')

def test_contract_3():
    rule('https_origin','https://example.org:443','https://example.org/path')

def test_contract_4():
    rule('integer_strict',1,True)

def test_contract_5():
    rule('finite_float',1.5,float('inf'))

def test_contract_6():
    rule('sha1_hex','a'*40,'a'*39)

def test_contract_7():
    rule('sha384_hex','b'*96,'b'*95)

def test_contract_8():
    rule('http_method_token','PATCH','get')

def test_contract_9():
    rule('utf8_text','é',chr(0xd800))

def test_contract_10():
    rule('nonempty_object',{'x':1},[])
