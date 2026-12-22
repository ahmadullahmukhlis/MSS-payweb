import pytest
import pyweb.database_column_default_contract as m
S=m.default_snapshot({"t":{"a":"0","b":None}})
def test_snapshot():assert S["schema"] is None
def test_capture(monkeypatch):
    monkeypatch.setattr(m,"default_inventory",lambda *a,**k:{"a":"0","b":None})
    assert m.default_snapshot_capture(None,["t"])==S
def test_json():assert '"schema":null' in m.default_snapshot_json(S)
def test_digest():assert len(m.default_snapshot_digest(S))==64
def test_load():assert m.default_snapshot_load(m.default_snapshot_json(S))==S
def test_diff():assert m.default_snapshot_diff(S,m.default_snapshot({"t":{"a":"1","b":None}}))["changed"]["t"]["changed"]==("a",)
def test_require():
    with pytest.raises(RuntimeError):m.default_snapshot_require(S,m.default_snapshot({"x":{"a":"0"}}))
def test_verify(monkeypatch):
    monkeypatch.setattr(m,"default_inventory",lambda *a,**k:S["tables"]["t"])
    assert m.default_snapshot_verify(None,S)==S
def test_summary():assert m.default_snapshot_summary(S)["defaulted"]==1
def test_select():assert m.default_snapshot_select(S,["t"])==S
