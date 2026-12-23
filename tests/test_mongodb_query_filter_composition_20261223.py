import pytest
from pyweb.mongo_query import Query
from pyweb.mongo_store import Documents
from unittest.mock import Mock
@pytest.fixture
def q():
    store=object.__new__(Documents)
    store.fields=('name','age')
    store.tenant='tenant-a'
    return Query(store)

def test_where_equal(q):
    assert q.where_equal('name','A').filters==( ('name','eq','A'), )

def test_where_not_equal(q):
    assert q.where_not_equal('name','A').filters[0][1]=='ne'

def test_where_in(q):
    assert q.where_in('name',['A','B']).filters[0][2]==('A','B')

def test_where_between(q):
    assert len(q.where_between('age',1,3).filters)==2

def test_where_all(q):
    assert len(q.where_all([('age','gt',1),('age','lt',5)]).filters)==2

def test_without_field(q):
    assert q.where_equal('name','A').without_field('name').filters==()

def test_clear_filters(q):
    assert q.where_equal('name','A').clear_filters().filters==()

def test_filter_fields(q):
    assert q.where_between('age',1,3).filter_fields()==('age',)

def test_count_matches(q):
    q.store.collection=Mock()
    q.store.collection.count_documents.return_value=4
    assert q.count_matches()==4
    q.store.collection.count_documents.assert_called_once_with({'$and':[{'tenant':'tenant-a'}]})

def test_combine(q):
    assert len(q.where_equal('name','A').combine(q.where_equal('age',1)).filters)==2
