from pyweb.validation import Validator
import pytest

v=Validator({'name':'required|string','age':'required|integer','note':'nullable|string'},reject_unknown=True)

def test_has_field():
    assert v.has_field('name')

def test_field_count():
    assert v.field_count()==3

def test_rule_count():
    assert v.rule_count('name')==1

def test_bail_enabled():
    assert v.bail_enabled('name')

def test_error_fields():
    assert v.error_fields({})==('name','age')

def test_error_count():
    assert v.error_count({})==2

def test_first_error():
    assert v.first_error({})=='Field is required.'

def test_field_errors():
    assert v.field_errors({},'name')==('Field is required.',)

def test_validate_result():
    assert v.validate_result({'name':'A','age':1})=={'valid':True,'data':{'name':'A','age':1},'errors':{}}

def test_validate_or_else():
    assert v.validate_or_else({},lambda errors:tuple(errors))==('name','age')
