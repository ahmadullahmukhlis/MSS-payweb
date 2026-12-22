import pytest
import pyweb.database_check_constraint_inventory as m
P=m.check_table_policy({"positive":"amount > 0"},exact=True)
R=[{"name":"positive","expression":"amount > 0"}]
def test_policy():assert P["exact"]
def test_report():assert m.check_policy_report(R,P)["ready"]
def test_require():
    with pytest.raises(RuntimeError):m.check_policy_require([],P)
def test_catalog():assert m.check_policy_catalog({"t":P})=={"t":P}
def test_audit(monkeypatch):
    monkeypatch.setattr(m,"check_inventory",lambda *a,**k:R)
    assert m.check_policy_audit(None,{"t":P})["t"]["ready"]
def test_failed():assert m.check_policy_failed({"t":{"ready":False}})==("t",)
def test_batch(monkeypatch):
    monkeypatch.setattr(m,"check_inventory",lambda *a,**k:R)
    assert m.check_policy_require_batch(None,{"t":P})["t"]["ready"]
def test_digest():assert len(m.check_policy_digest({"t":P}))==64
def test_changes():assert m.check_policy_changes({"t":P},{"x":P})["removed"]==("t",)
def test_gate(monkeypatch):
    monkeypatch.setattr(m,"check_inventory",lambda *a,**k:R)
    assert m.check_policy_release_gate(None,{"t":P})()
