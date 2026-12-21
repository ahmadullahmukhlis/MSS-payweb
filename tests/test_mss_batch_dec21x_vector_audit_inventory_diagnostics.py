from pyweb import ai_vector_collection_dimension_audit as m
import pytest
r={'checked':4,'invalid':['a','b'],'truncated':False}

def test_audit_invalid_keys():
    assert m.audit_invalid_keys(r)==('a','b')

def test_audit_contains_invalid():
    assert m.audit_contains_invalid(r,'a')

def test_audit_complete():
    assert m.audit_complete(r)

def test_audit_valid_ratio():
    assert m.audit_valid_ratio(r)==0.5

def test_audit_require_complete():
    assert m.audit_require_complete(r)==r

def test_audit_require_coverage():
    assert m.audit_require_coverage(r,4)==r

def test_audit_require_invalid_ratio():
    assert m.audit_require_invalid_ratio(r,0.5)==r

def test_audit_fleet_summary():
    assert m.audit_fleet_summary({'x':r})['x']['invalid']==2

def test_audit_fleet_require_clean():
    assert m.audit_fleet_require_clean({'x':{'checked':1,'invalid':[],'truncated':False}})

def test_audit_regression_gate():
    assert m.audit_regression_gate(r,r)['newly_flagged']==()
