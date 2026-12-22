from decimal import Decimal
import pytest
from pyweb import validation_decimal_precision as m
@pytest.fixture
def policy():return {"precision":8,"scale":2}

def test_fixed_weight_policy(policy):
    assert m.fixed_weight_policy([1,2])==(1,2)

def test_allocate_weighted_fixed(policy):
    assert m.allocate_weighted_fixed("0.05",[1,2],**policy)==(Decimal("0.02"),Decimal("0.03"))

def test_fixed_allocation_report(policy):
    assert m.fixed_allocation_report("-0.05",[1,2],**policy)["minor_total"]==-5

def test_fixed_minmax(policy):
    assert m.fixed_minmax(["1.10","2.00"],**policy)==(Decimal("1.10"),Decimal("2.00"))

def test_fixed_mean_exact(policy):
    assert m.fixed_mean_exact(["1","3"],**policy)==Decimal("2.00")

def test_fixed_cumulative(policy):
    assert m.fixed_cumulative(["1","2"],**policy)==(Decimal("1"),Decimal("3"))

def test_fixed_absolute(policy):
    assert m.fixed_absolute("-1.02",**policy)==Decimal("1.02")

def test_fixed_negate(policy):
    assert m.fixed_negate("1.02",**policy)==Decimal("-1.02")

def test_fixed_clamp(policy):
    assert m.fixed_clamp("9","1","5",**policy)==Decimal("5")

def test_fixed_reconcile(policy):
    assert m.fixed_reconcile("0.05",["0.02","0.03"],**policy)["balanced"]

def test_allocation_conservation(policy):
    for amount in ("0.01","-0.01","10.01"):
        parts=m.allocate_weighted_fixed(amount,[1,0,3],**policy)
        assert parts[1]==0
        assert m.fixed_reconcile(amount,parts,**policy)["balanced"]
