import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model

class PredicateRecord(Model):
    __tablename__='dec21_predicate_records'
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str | None]
    score: Mapped[int | None]
    active: Mapped[bool | None]

@pytest.fixture
def query():
    db=Database('sqlite://')
    PredicateRecord.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([PredicateRecord(id=1,name='Alpha',score=10,active=True),PredicateRecord(id=2,name='',score=None,active=False),PredicateRecord(id=3,name=None,score=5,active=None)])
        s.flush()
        yield PredicateRecord.query(s)
    db.engine.dispose()

def test_where_not_null_any(query):
    assert [row.id for row in query.where_not_null_any(['name','score']).order_by('id').get()] == [1,2,3]

def test_where_true(query):
    assert [row.id for row in query.where_true('active').order_by('id').get()] == [1]

def test_where_false(query):
    assert [row.id for row in query.where_false('active').order_by('id').get()] == [2]

def test_where_empty_string(query):
    assert [row.id for row in query.where_empty_string('name').order_by('id').get()] == [2]

def test_where_not_empty_string(query):
    assert [row.id for row in query.where_not_empty_string('name').order_by('id').get()] == [1]

def test_where_lower_equal(query):
    assert [row.id for row in query.where_lower_equal('name','ALPHA').order_by('id').get()] == [1]

def test_where_length_between(query):
    assert [row.id for row in query.where_length_between('name',1,8).order_by('id').get()] == [1]

def test_where_distinct_from(query):
    assert [row.id for row in query.where_distinct_from('score',10).order_by('id').get()] == [2,3]

def test_where_not_distinct_from(query):
    assert [row.id for row in query.where_not_distinct_from('score',None).order_by('id').get()] == [2]

def test_where_modulo(query):
    assert [row.id for row in query.where_modulo('score',2).order_by('id').get()] == [1]
