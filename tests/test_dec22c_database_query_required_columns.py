import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy import select
from types import SimpleNamespace as N
import pyweb.database_query_required_columns as m
class B(DeclarativeBase):pass
class Row(B):
    __tablename__="required_cols_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]
Q=N(model=Row,statement=select(Row),_new=lambda s:s)
def test_names():assert "secret" not in m.public_column_names(Q)
def test_selection():
    with pytest.raises(ValueError):m.public_column_selection(Q,["secret"])
def test_select():assert m.public_select_columns(Q,["name"]) is not None
def test_rows(monkeypatch):
    monkeypatch.setattr(m,"projection_rows",lambda q,n,**k:n)
    assert m.public_projection_rows(Q,["name"])==("name",)
def test_loaded():assert "name" in m.column_loaded_inventory(Row(name="a"))
def test_unloaded():assert "id" in m.column_unloaded_inventory(Row(name="a"))
def test_require():
    with pytest.raises(RuntimeError):m.column_require_loaded(Row(),["name"])
def test_record():assert m.column_loaded_record(Row(name="a"),["name"])=={"name":"a"}
def test_report():assert "name" in m.column_loaded_report(Row())["unloaded"]
def test_auth():
    with pytest.raises(PermissionError):m.public_projection_authorized(Q,["name"],actor=None,authorize=lambda *_:True)
