import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_query_projection_budget import project
class B68Projected(Model):
    __tablename__="b68_projected"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[str]
@pytest.fixture
def query():
    db=Database("sqlite://")
    B68Projected.__table__.create(db.engine)
    with db.transaction() as s:
        B68Projected.create(s,id=1,value="a")
        B68Projected.create(s,id=2,value="b")
        yield B68Projected.query(s).order_by("id")
def test_zero(query): assert project(query.limit(0),["id"])==[]
def test_one(query): assert project(query.limit(1),["id"],max_rows=1)==[{"id":1}]
def test_over(query):
    with pytest.raises(ValueError): project(query,["id"],max_rows=1)
def test_offset(query): assert project(query.offset(1),["id"],max_rows=1)==[{"id":2}]
def test_generator(query): assert project(query.limit(1),iter(["value"]))==[{"value":"a"}]
@pytest.mark.parametrize("columns,opts",[("id",{}),([[]],{}),(["id","id"],{}),(["id","value"],{"max_columns":1}),(["id"],{"max_columns":True})])
def test_invalid(query,columns,opts):
    with pytest.raises(ValueError): project(query,columns,**opts)
