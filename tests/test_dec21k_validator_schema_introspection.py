import pytest
from pyweb.validation import Validator, ValidationError

def validator():
    return Validator({'a':'required|integer','b':'nullable|string','c':'sometimes|boolean','d':'present|integer','e':'missing','f':'bail|string'}, reject_unknown=True)

def test_optional_fields():
    assert validator().optional_fields() == ('b','c','f')

def test_nullable_fields():
    assert validator().nullable_fields() == ('b',)

def test_conditional_fields():
    assert Validator({'a':'required_if:b,on','b':'string'}).conditional_fields() == ('a',)

def test_sometimes_fields():
    assert validator().sometimes_fields() == ('c',)

def test_present_fields():
    assert validator().present_fields() == ('d',)

def test_prohibited_fields():
    assert validator().prohibited_fields() == ('e',)

def test_unknown_fields():
    assert validator().unknown_fields({'a':1,'x':2}) == ('x',)
    with pytest.raises(TypeError): validator().unknown_fields([])

def test_validate_only():
    assert validator().validate_only({'a':1,'d':2},'a') == {'a':1}
    with pytest.raises(ValidationError): validator().validate_only({'a':1},'a')

def test_validate_except():
    assert validator().validate_except({'a':1,'d':2},'a') == {'d':2}
    with pytest.raises(ValidationError): validator().validate_except({'a':1},'d')

def test_validate_input():
    assert validator().validate_input({'a':1,'d':2}).integer('a') == 1
    with pytest.raises(ValidationError): validator().validate_input({'a':1})
