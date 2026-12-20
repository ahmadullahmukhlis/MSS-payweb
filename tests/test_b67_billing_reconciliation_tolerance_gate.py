import pytest
from pyweb.billing_reconciliation_tolerance_gate import cumulative_reconciliation_gate
def row(ref,amount,currency="USD"): return dict(reference=ref,amount_minor=amount,currency=currency)
def gate(a,b,**kw):
    opts=dict(tolerances={"USD":5},aggregate_tolerances={"USD":5})
    opts.update(kw)
    return cumulative_reconciliation_gate(a,b,**opts)
def test_exact_match(): assert gate([row("x",10)],[row("x",10)])["ready"]
def test_boundary(): assert gate([row("x",10)],[row("x",15)])["ready"]
def test_net_cancellation():
    x=gate([row("x",10),row("y",10)],[row("x",14),row("y",6)])
    assert x["difference_minor"]["USD"]==0 and not x["ready"]
def test_absolute_total(): assert gate([row("x",10)],[row("x",7)])["absolute_difference_minor"]=={"USD":3}
def test_exceeded(): assert gate([row("x",10)],[row("x",16)])["aggregate_exceeded"]==("USD",)
def test_missing(): assert not gate([row("x",1)],[])["ready"]
def test_currency_split():
    x=gate([row("x",10),row("y",10,"EUR")],[row("x",11),row("y",12,"EUR")],tolerances={"USD":5,"EUR":5},aggregate_tolerances={"USD":1,"EUR":2})
    assert x["ready"] and x["absolute_difference_minor"]=={"EUR":2,"USD":1}
def test_invalid_budget():
    with pytest.raises(ValueError): gate([],[],aggregate_tolerances={"USD":True})
def test_missing_budget():
    with pytest.raises(ValueError): gate([],[],aggregate_tolerances={})
def test_inventory_bound():
    with pytest.raises(ValueError): gate([row("x",1),row("y",1)],[],maximum=1)
