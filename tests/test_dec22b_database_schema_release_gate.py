import pytest
import pyweb.database_schema_release_gate as m
C=m.schema_release_contract({"users":["id"]},{"users":["id"]})
def test_contract():assert C["tables"]["users"]==("id",)
def test_digest():assert len(m.schema_release_contract_digest(C))==64
def test_inspect(monkeypatch):
    monkeypatch.setattr(m,"schema_gate",lambda *a,**k:m.SchemaReport({},{}))
    assert m.schema_release_inspect(None,C)["ready"]
def test_require(monkeypatch):
    monkeypatch.setattr(m,"schema_gate",lambda *a,**k:m.SchemaReport({"x":"missing"},{}))
    with pytest.raises(RuntimeError):m.schema_release_contract_require(None,C)
def test_merge():assert m.schema_release_contract_merge(C,m.schema_release_contract({"users":["name"]},{}))["tables"]["users"]==("id","name")
def test_changes():assert m.schema_release_contract_changes(C,m.schema_release_contract({"users":["id","name"]},{"users":["id"]}))["columns_added"]=={"users":("name",)}
def test_fleet(monkeypatch):
    monkeypatch.setattr(m,"schema_gate",lambda *a,**k:m.SchemaReport({},{}))
    assert m.schema_release_contract_fleet({"db":(None,C)})["db"]["ready"]
def test_unready():assert m.schema_release_unready({"db":{"ready":False}})==("db",)
def test_fleet_gate(monkeypatch):
    monkeypatch.setattr(m,"schema_gate",lambda *a,**k:m.SchemaReport({"x":"missing"},{}))
    with pytest.raises(RuntimeError):m.schema_release_require_fleet({"db":(None,C)})
def test_select():assert m.schema_release_select(C,["users"])==C
