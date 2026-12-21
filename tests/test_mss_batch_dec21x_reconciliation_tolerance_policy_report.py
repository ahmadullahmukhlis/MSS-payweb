from pyweb import billing_reconciliation_tolerance_gate as m
import pytest
a=[{'reference':'a','currency':'AFN','amount_minor':100}]
b=[{'reference':'a','currency':'AFN','amount_minor':102}]
p={'AFN':3}
report=m.reconciliation_gate(a,b,tolerances=p)

def test_tolerance_policy():
    assert m.tolerance_policy(p)==p

def test_tolerance_currencies():
    assert m.tolerance_currencies(p)==('AFN',)

def test_tolerance_change_report():
    assert m.tolerance_change_report(p,{'AFN':4})['changed']==('AFN',)

def test_gate_exception_count():
    assert m.gate_exception_count(report)==1

def test_gate_reference_count():
    assert m.gate_reference_count(report)==1

def test_gate_acceptance_ratio():
    assert m.gate_acceptance_ratio(report)==1

def test_require_reconciliation_gate():
    assert m.require_reconciliation_gate(a,b,tolerances=p)==report

def test_require_cumulative_gate():
    assert m.require_cumulative_gate(a,b,tolerances=p,aggregate_tolerances=p)['ready']

def test_gate_aggregate_remaining():
    assert m.gate_aggregate_remaining(m.cumulative_reconciliation_gate(a,b,tolerances=p,aggregate_tolerances=p),p)=={'AFN':1}

def test_gate_summary():
    assert m.gate_summary(report)=={'references':1,'exceptions':1,'rejected':0,'ready':True}

