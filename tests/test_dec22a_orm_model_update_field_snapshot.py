import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_model_update_field_snapshot import *
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="audit_dec22a"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]
@pytest.fixture
def item():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine)
    with Session(engine) as s,s.begin():
        row=Item(id=1,name="old",secret="hidden");s.add(row);s.flush()
        yield s,row
    engine.dispose()
def test_policy(item):
    _,r=item
    with pytest.raises(ValueError):audit_field_policy(r,["secret"])
def test_values(item):
    _,r=item;assert audit_field_values(r,["name"])=={"name":"old"}
def test_delta():assert audit_field_delta({"a":1},{"a":2})["a"]["current"]==2
def test_fields(item):
    _,r=item;r.name="new";assert audit_change_fields(r,["name"])==("name",)
def test_known():
    with pytest.raises(ValueError):audit_require_known({"a":{"previous_known":False}})
def test_filter():assert audit_change_filter({"a":{"current":1}},["a"])=={"a":{"current":1}}
def test_document(item):
    _,r=item;r.name="new";assert audit_change_document(r,["name"],actor=1,authorize=lambda *_:True)["identity"]==(1,)
def test_summary():assert audit_change_summary({"a":{"previous_known":False}})["unknown_previous"]==("a",)
def test_record(item):
    s,r=item;r.name="new";seen=[]
    audit_flush_record(s,r,["name"],lambda s,d:seen.append(d),actor=1,authorize=lambda *_:True)
    assert seen[0]["changes"]["name"]["current"]=="new"
def test_action(item):
    _,r=item;assert audit_snapshot_action(r,["name"],lambda x:setattr(x,"name","new"))["changes"]["name"]["previous"]=="old"
