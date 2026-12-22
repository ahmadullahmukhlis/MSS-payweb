import pytest
from fractions import Fraction
import pyweb.database_index_prefix_coverage as m
R=[{"name":"ix","columns":["a","b"],"unique":False}]
Q={"a":{"columns":["a"],"weight":3},"c":{"columns":["c"],"weight":1}}
def test_contract():assert m.index_workload_contract(Q)["a"]["columns"]==("a",)
def test_report():assert m.index_workload_report(R,Q)["missing"]==("c",)
def test_ratio():assert m.index_workload_ratio(m.index_workload_report(R,Q))==Fraction(3,4)
def test_priority():assert m.index_workload_priority(R,Q)==("c",)
def test_require():
    with pytest.raises(RuntimeError):m.index_workload_require(R,Q)
def test_audit(monkeypatch):
    monkeypatch.setattr(m,"index_inventory",lambda *a,**k:R)
    assert m.index_workload_audit(None,"t",Q)["covered_weight"]==3
def test_batch(monkeypatch):
    monkeypatch.setattr(m,"index_inventory",lambda *a,**k:R)
    assert "t" in m.index_workload_batch(None,{"t":Q})
def test_batch_ratio():assert m.index_workload_batch_ratio({"t":m.index_workload_report(R,Q)})==Fraction(3,4)
def test_regression():assert m.index_workload_regression(m.index_workload_report(R,Q),m.index_workload_report([],Q))["lost"]==("a",)
def test_gate(monkeypatch):
    monkeypatch.setattr(m,"index_inventory",lambda *a,**k:R)
    assert m.index_workload_gate(None,{"t":Q},minimum_percent=75)()
