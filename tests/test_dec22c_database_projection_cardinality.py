import pytest
import pyweb.database_projection_cardinality as m
R=[{"a":1,"b":2,"v":3}];K=["a","b"]
def test_fields():assert m.composite_projection_fields(["a","b","v"],K)==tuple(K)
def test_key():assert m.composite_projection_key(R[0],K)==(1,2)
def test_index():
    with pytest.raises(m.CardinalityError):m.composite_projection_index(R+R,K)
def test_query(monkeypatch):
    monkeypatch.setattr(m,"checked_projection",lambda *a,**k:R)
    assert m.composite_query_index(None,["a","b","v"],K)=={(1,2):R[0]}
def test_inventory():assert m.composite_expected_inventory([(1,2)],K)==((1,2),)
def test_reconcile():assert m.composite_projection_reconcile(R,K,[(1,3)])["missing"]==((1,3),)
def test_require():assert m.composite_projection_require(R,K,[(1,2)])==tuple(R)
def test_lookup():assert m.composite_projection_lookup(R,K,(1,2))==R[0]
def test_changes():assert m.composite_projection_changes(R,[{**R[0],"v":4}],K)["changed"]==((1,2),)
def test_query_reconcile(monkeypatch):
    monkeypatch.setattr(m,"checked_projection",lambda *a,**k:R)
    assert m.composite_query_reconcile(None,["a","b","v"],K,[(1,2)])["missing"]==()
