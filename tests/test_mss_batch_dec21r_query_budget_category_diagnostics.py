from pyweb import database_query_budget as m
from sqlalchemy import create_engine
import pytest
stats={'count':3,'categories':{'SELECT':2,'UPDATE':1}}

def test_query_checkpoint():
    assert m.query_checkpoint(stats)==3

def test_queries_since():
    assert m.queries_since(stats,1)==2

def test_query_category_count():
    assert m.query_category_count(stats,'SELECT')==2

def test_query_category_remaining():
    assert m.query_category_remaining(stats,'UPDATE',2)==1

def test_query_category_overruns():
    assert m.query_category_overruns(stats,{'SELECT':1,'UPDATE':2})=={'SELECT':1,'UPDATE':0}

def test_assert_query_category_at_most():
    assert m.assert_query_category_at_most(stats,'SELECT',2)

def test_assert_query_category_absent():
    assert m.assert_query_category_absent(stats,'DELETE')

def test_query_category_delta():
    assert m.query_category_delta({'count':1,'categories':{'SELECT':1}},stats)=={'SELECT':1,'UPDATE':1}

def test_query_category_report():
    assert not m.query_category_report(stats,{'SELECT':1})['valid']

def test_query_category_gate():
    assert _gate()==(1,{'counts':{'SELECT':1},'remaining':{'SELECT':0},'overruns':{'SELECT':0},'valid':True})

def _gate():
    engine=create_engine('sqlite://')
    try:
        with engine.connect() as c: return m.query_category_gate(c,{'SELECT':1},lambda:c.exec_driver_sql('SELECT 1').scalar())
    finally: engine.dispose()

def test_category_failure():
    with pytest.raises(AssertionError): m.assert_query_category_absent(stats,'UPDATE')
