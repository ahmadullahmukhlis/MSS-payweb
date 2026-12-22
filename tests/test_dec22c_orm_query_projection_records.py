import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace as N
from pyweb.orm_query_projection_records import *
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="project_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
C=projection_contract(Row,["id","name"],{"name":str.upper})
@pytest.fixture
def q():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        s.add(Row(id=1,name="a"));s.commit();yield N(model=Row,session=s,_select=lambda:select(Row))
    e.dispose()
def test_contract():assert C["fields"]==("id","name")
def test_apply():assert projection_apply({"id":1,"name":"a"},C)["name"]=="A"
def test_records(q):assert projection_contract_records(q,C)==({"id":1,"name":"A"},)
def test_registry():assert "public" in projection_registry(Row,{"public":C})
def test_named(q):assert projection_named(q,{"public":C},"public")[0]["name"]=="A"
def test_auth(q):
    with pytest.raises(PermissionError):projection_authorized(q,C,actor=None,authorize=lambda *_:True)
def test_unique():assert projection_require_unique([{"id":1}],"id")=={1:{"id":1}}
def test_report(q):assert projection_contract_report(q,C)["count"]==1
def test_changes():assert projection_field_changes(C,C)["added"]==()
def test_select():assert projection_contract_select(Row,C,["id"])["transforms"]=={}
