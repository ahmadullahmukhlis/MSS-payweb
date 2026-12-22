import pytest
from types import SimpleNamespace as N
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_scoped_keyset_export import *
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="export_dec22a"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]
Q=N(model=Item)
@pytest.fixture(autouse=True)
def pages(monkeypatch):
    import pyweb.orm_scoped_keyset_export as m
    monkeypatch.setattr(m,"export_pages",lambda *a,**k:iter([[Item(id=1,name="=x",secret="hidden")]]))
def test_policy():
    with pytest.raises(ValueError):export_field_policy(Q,["secret"])
def test_projection():assert export_projection(Q,Item(id=1),["id"])=={"id":1}
def test_pages():assert list(export_projected_pages(Q,["id"]))==[({"id":1},)]
def test_rows():assert list(export_projected_rows(Q,["id"]))==[{"id":1}]
def test_cell():assert export_csv_cell(" =1")=="' =1"
def test_csv():assert list(export_csv_lines(Q,["name"]))==["name\r\n","'=x\r\n"]
def test_json():assert list(export_json_lines(Q,["id"]))==['{"id":1}\n']
def test_budget():
    with pytest.raises(ValueError):list(export_byte_budget(["é"],maximum=1))
def test_authorized():
    with pytest.raises(PermissionError):export_authorized_rows(Q,["id"],actor=None,authorize=lambda *_:True)
def test_response():assert export_stream_response(Q,["id"],actor=1,authorize=lambda *_:True).headers["cache-control"]=="no-store"
