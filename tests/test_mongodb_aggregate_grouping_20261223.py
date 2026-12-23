import pytest
from unittest.mock import Mock
from pyweb.mongo_aggregates import *
from pyweb.mongo_query import Query
from pyweb.mongo_store import Documents
@pytest.fixture
def q():
    s=object.__new__(Documents);s.fields=frozenset({'age','category'});s.tenant='a';s.collection=Mock()
    s.collection.aggregate.return_value=[]
    return Query(s)

def test_sum_values(q):
    assert sum_values(q,'age')==0

def test_average_value(q):
    assert average_value(q,'age') is None

def test_minimum_value(q):
    assert minimum_value(q,'age') is None

def test_maximum_value(q):
    assert maximum_value(q,'age') is None

def test_numeric_summary(q):
    assert numeric_summary(q,'age')['count']==0
    assert q.store.collection.aggregate.call_args.args[0][0]=={'$match':{'$and':[{'tenant':'a'}]}}

def test_group_counts(q):
    q.store.collection.aggregate.return_value=[{'_id':'x','count':3}]
    assert group_counts(q,'category')==[{'value':'x','count':3}]

def test_group_numeric(q):
    assert group_numeric(q,'category','age','sum')==[]

def test_numeric_count(q):
    assert numeric_count(q,'age')==0

def test_distinct_count(q):
    assert distinct_count(q,'category')==0

def test_numeric_range(q):
    assert numeric_range(q,'age') is None
