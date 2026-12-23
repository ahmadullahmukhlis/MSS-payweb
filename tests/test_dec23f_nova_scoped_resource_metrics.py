import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import Mapped,mapped_column,Session
from contextlib import contextmanager
from pyweb.database import Model
from pyweb.nova_resources import Resource
from pyweb.nova_counts import *
class Dec23FNovaItem(Model):
    __tablename__="dec23f_nova_item"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    owner:Mapped[int]=mapped_column(Integer)
    name:Mapped[str]=mapped_column(String)
    amount:Mapped[int|None]=mapped_column(Integer,nullable=True)
@pytest.fixture
def service():
    e=create_engine("sqlite://");Dec23FNovaItem.__table__.create(e)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    db=DB()
    with db.transaction() as s:
        s.add_all([Dec23FNovaItem(id=1,owner=1,name="a",amount=5),Dec23FNovaItem(id=2,owner=1,name="b",amount=None),Dec23FNovaItem(id=3,owner=2,name="secret",amount=99)])
    r=Resource(Dec23FNovaItem,("name","amount"),lambda u:Dec23FNovaItem.owner==u,lambda u,op:u is not None and op in ("list","metric:amount","metric:name"))
    yield AdminResources(db,{"items":r})
    e.dispose()
def test_scope(service):
    with pytest.raises(HTTPException): count_resource_scope(service,None,"items")
def test_count(service):
    assert scoped_resource_count(service,1,"items")==2
def test_field(service):
    with pytest.raises(HTTPException): count_resource_field(service,1,"items","owner")
def test_complete(service):
    assert resource_field_completeness(service,1,"items","amount")=={"total":2,"non_null":1,"null":1}
def test_distinct(service):
    assert resource_distinct_field_count(service,1,"items","amount",include_null=True)==2
def test_groups(service):
    assert resource_group_counts(service,1,"items","name")==({"value":"a","count":1},{"value":"b","count":1})
def test_numeric(service):
    assert resource_numeric_summary(service,1,"items","amount")["sum"]==5
def test_batch(service):
    assert resource_metric_batch(service,1,"items",["name","amount"])["amount"]=={"non_null":1,"null":1}
def test_gate(service):
    assert not resource_count_gate(service,1,{"items":1})["ready"]
def test_delta():
    assert resource_count_delta({"items":1},{"items":2})=={"items":1}
def test_boolean_scope_denied(service):
    r=Resource(Dec23FNovaItem,("name",),lambda u:True,lambda u,op:True)
    bad=AdminResources(service.db,{"items":r})
    with pytest.raises(HTTPException): resource_counts(bad,1,["items"])
