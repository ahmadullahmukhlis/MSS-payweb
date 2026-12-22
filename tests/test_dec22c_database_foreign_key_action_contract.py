import pytest
import pyweb.database_foreign_key_action_contract as m
A={("id",):{"ondelete":"NO ACTION","onupdate":"NO ACTION"}}
B={("id",):{"ondelete":"CASCADE","onupdate":"NO ACTION"}}
S=m.action_snapshot({"t":A});T=m.action_snapshot({"t":B})
def test_snapshot():assert S["tables"]["t"][0]["columns"]==["id"]
def test_validate():assert m.action_snapshot_validate(S)==S
def test_capture(monkeypatch):
    monkeypatch.setattr(m,"foreign_key_action_batch",lambda *a,**k:{"t":A})
    assert m.action_snapshot_capture(None,["t"])==S
def test_digest():assert len(m.action_snapshot_digest(S))==64
def test_diff():assert m.action_snapshot_diff(S,T)["changed"]["t"]["changed"]==(("id",),)
def test_destructive():assert m.action_snapshot_destructive(T)=={"t":(("id",),)}
def test_new():assert m.action_snapshot_new_destructive(S,T)=={"t":(("id",),)}
def test_require():
    with pytest.raises(RuntimeError):m.action_snapshot_require_no_new_destructive(S,T)
def test_report():assert m.action_snapshot_report(T)["destructive"]==1
def test_verify(monkeypatch):
    monkeypatch.setattr(m,"foreign_key_action_batch",lambda *a,**k:{"t":A})
    assert m.action_snapshot_verify(None,S)==S
