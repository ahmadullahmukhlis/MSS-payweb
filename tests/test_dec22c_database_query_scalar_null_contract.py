import pytest
import pyweb.database_query_scalar_null_contract as m
C=m.scalar_type_contract(int);R={"found":True,"value":1}
def test_result():assert m.scalar_result_validate(R)==R
def test_contract():assert C["expected"] is int
def test_validate():
    with pytest.raises(ValueError):m.scalar_validate_type({"found":True,"value":True},C)
def test_checked(monkeypatch):
    monkeypatch.setattr(m,"scalar_or_missing",lambda *_:R)
    assert m.scalar_checked(None,"a",C)==R
def test_transform(monkeypatch):
    monkeypatch.setattr(m,"scalar_or_missing",lambda *_:R)
    assert m.scalar_checked_transform(None,"a",C,lambda x:x+1)==2
def test_batch(monkeypatch):
    monkeypatch.setattr(m,"scalar_or_missing",lambda *_:R)
    assert m.scalar_contract_batch([None],"a",C)==(R,)
def test_counts():assert m.scalar_contract_counts([R],C)=={"value":1}
def test_match():assert not m.scalar_contract_match(R,{"found":True,"value":True})
def test_auth():
    with pytest.raises(PermissionError):m.scalar_authorized(None,"a",C,actor=None,authorize=lambda *_:True)
def test_report(monkeypatch):
    monkeypatch.setattr(m,"scalar_or_missing",lambda *_:R)
    assert m.scalar_contract_report(None,"a",C)["type"]=="int"
