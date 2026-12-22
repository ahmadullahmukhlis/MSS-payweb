from pyweb import billing_reconciliation_tolerance_gate as m
import pytest
p={'USD':5}
a={'matched':('a',),'within_tolerance':('b',),'rejected':(),'ready':True,'difference_minor':{'USD':3}}

def test_tolerance_policy_digest():
    assert len(m.tolerance_policy_digest(p))==64

def test_tolerance_require_digest():
    assert m.tolerance_require_digest(p,m.tolerance_policy_digest(p))==p

def test_tolerance_policy_merge():
    assert m.tolerance_policy_merge(p,{'EUR':2})=={'USD':5,'EUR':2}

def test_tolerance_policy_tighten():
    assert m.tolerance_policy_tighten(p,{'USD':3})=={'USD':3}

def test_gate_validate_report():
    assert m.gate_validate_report(a)==a

def test_gate_reference_status():
    assert m.gate_reference_status(a)=={'a':'matched','b':'within_tolerance'}

def test_gate_status_changes():
    assert m.gate_status_changes(a,a)=={}

def test_gate_require_acceptance():
    assert m.gate_require_acceptance(a,numerator=1,denominator=1)==1

def test_gate_require_no_regression():
    assert m.gate_require_no_regression(a,a)=={}

def test_gate_audit_document():
    assert m.gate_audit_document(a,p)['summary']['references']==2
