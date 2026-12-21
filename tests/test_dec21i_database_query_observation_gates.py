from sqlalchemy import create_engine,text

def _run(fn):
    engine=create_engine('sqlite://')
    try:
        with engine.connect() as c: return fn(c,1,lambda:c.scalar(text('select 1')))
    finally: engine.dispose()
def _category(fn):
    engine=create_engine('sqlite://')
    try:
        with engine.connect() as c,fn(c,{'SELECT':1}) as stats: c.scalar(text('select 1'))
        return stats
    finally: engine.dispose()
def _gate(fn): return _run(fn)
from pyweb.database_query_budget import assert_query_at_most, assert_query_at_least, assert_query_range, query_category_counts, assert_query_categories, query_budget_utilization, query_budget_observed, query_category_budget, query_budget_compare, query_budget_gate

def test_assert_query_at_most():
    assert assert_query_at_most({'count':1},2)


def test_assert_query_at_least():
    assert assert_query_at_least({'count':1},1)


def test_assert_query_range():
    assert assert_query_range({'count':1},1,2)


def test_query_category_counts():
    assert query_category_counts({'count':1,'categories':{'SELECT':1}})=={'SELECT':1}


def test_assert_query_categories():
    assert assert_query_categories({'count':1,'categories':{'SELECT':1}},{'SELECT':1})


def test_query_budget_utilization():
    assert query_budget_utilization({'count':1},2)==.5


def test_query_budget_observed():
    assert _run(query_budget_observed)[1]['count']==1


def test_query_category_budget():
    assert _category(query_category_budget)=={'count':1,'categories':{'SELECT':1}}


def test_query_budget_compare():
    assert query_budget_compare({'count':1},{'count':3})=={'count':2}


def test_query_budget_gate():
    assert _gate(query_budget_gate)==1
