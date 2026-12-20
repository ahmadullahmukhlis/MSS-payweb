import pytest
from pyweb.billing_reconciliation_tolerance_gate import reconciliation_gate
def row(amount=100,id='a',currency='USD'): return dict(reference=id,amount_minor=amount,currency=currency)
def run(a,b,**kw):
    opts=dict(tolerances={'USD':2,'AFN':1});opts.update(kw)
    return reconciliation_gate(a,b,**opts)

def test_exact_match():
    assert run([row()],[row()])['matched']==('a',)

def test_within_tolerance():
    assert run([row()],[row(102)])['ready']

def test_above_tolerance():
    assert run([row()],[row(103)])['rejected']==('a',)

def test_missing_entry():
    assert not run([row(0)],[])['ready']

def test_unexpected_entry():
    assert not run([],[row(0)])['ready']

def test_currency_mismatch():
    assert not run([row()],[row(currency='AFN')])['ready']

def test_offsets_not_netted():
    assert not run([row(),row(id='b')],[row(110),row(90,id='b')])['ready']

def test_unknown_currency():
    with pytest.raises(ValueError): run([row(currency='EUR')],[])

def test_duplicate_reference():
    with pytest.raises(ValueError): run([row(),row()],[])

def test_inventory_bound():
    with pytest.raises(ValueError): run([row(),row(id='b')],[],maximum=1)
