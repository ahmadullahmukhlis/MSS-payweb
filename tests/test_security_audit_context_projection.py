import pytest
from pyweb.security_audit_context_projection import audit_context

def test_allowlist():
    assert audit_context({'id':1,'extra':'x'},['id'])=={'id':1}

def test_missing_field():
    assert audit_context({},['id'])=={}

def test_secret_redacted():
    assert audit_context({'token':'secret'},['token'])=={'token':'[REDACTED]'}

def test_case_insensitive():
    assert audit_context({'API_KEY':'x'},['API_KEY'])=={'API_KEY':'[REDACTED]'}

def test_null_preserved():
    assert audit_context({'id':None},['id'])=={'id':None}

def test_nested_rejected():
    with pytest.raises(ValueError): audit_context({'id':{'secret':'x'}},['id'])

def test_nonfinite():
    with pytest.raises(ValueError): audit_context({'id':float('nan')},['id'])

def test_control_rejected():
    with pytest.raises(ValueError): audit_context({'id':'x\ny'},['id'])

def test_byte_budget():
    with pytest.raises(ValueError): audit_context({'id':'abc'},['id'],maximum_bytes=2)

def test_duplicate_fields():
    with pytest.raises(ValueError): audit_context({'id':1},['id','id'])
