import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database,SoftDeletes
from pyweb.orm_query_projection_records import project
class Item(Model,SoftDeletes):
    __tablename__='projection_limit_b42'
    __hidden__=('private',)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    private:Mapped[str]
@pytest.fixture
def query():
    db=Database('sqlite://')
    Item.__table__.create(db.engine)
    with db.transaction() as s:
        for i in range(1,5): Item.create(s,id=i,name=str(i),private='hidden')
        Item.find(s,4).delete(s)
        yield Item.query(s).order_by('id')
    db.engine.dispose()

def test_limit_preserved(query):
    assert project(query.limit(1),'id')==[{'id':1}]

def test_zero_limit(query):
    assert project(query.limit(0),'id')==[]

def test_offset_preserved(query):
    assert project(query.offset(1).limit(1),'id')==[{'id':2}]

def test_scope_preserved(query):
    assert project(query.where('id',2),'id')==[{'id':2}]

def test_soft_delete_scope(query):
    assert len(project(query,'id'))==3

def test_with_trashed(query):
    assert len(project(query.with_trashed(),'id'))==4

def test_max_rows(query):
    with pytest.raises(ValueError): project(query,'id',max_rows=2)

def test_hidden_field(query):
    with pytest.raises(ValueError): project(query,'private')

def test_duplicate_field(query):
    with pytest.raises(ValueError): project(query,'id','id')

def test_invalid_field_type(query):
    with pytest.raises(ValueError): project(query,[])
