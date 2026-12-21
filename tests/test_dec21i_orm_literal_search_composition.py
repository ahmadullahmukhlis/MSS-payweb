from sqlalchemy import Table,MetaData,Column,String,select
from pyweb.orm_query_literal_search import escape_search_term, search_pattern, search_columns, search_expression, search_fields_query, search_terms, search_all_terms, search_any_terms, search_exclude, search_policy_query

def test_escape_search_term():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert escape_search_term('a_%')=='a!_!%'


def test_search_pattern():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert search_pattern('a',mode='prefix')=='a%'


def test_search_columns():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert search_columns(cols,['name'])==(cols['name'],)


def test_search_expression():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert 'LIKE' in str(search_expression([cols['name']],'a')).upper()


def test_search_fields_query():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert 'WHERE' in str(search_fields_query(stmt,cols,['name'],'a'))


def test_search_terms():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert search_terms('red red blue')==('red','blue')


def test_search_all_terms():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert ' AND ' in str(search_all_terms(stmt,[cols['name']],'a b'))


def test_search_any_terms():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert ' OR ' in str(search_any_terms(stmt,[cols['name']],'a b'))


def test_search_exclude():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert 'NOT' in str(search_exclude(stmt,[cols['name']],'a')).upper()


def test_search_policy_query():
    t=Table('items',MetaData(),Column('name',String));cols=t.c;stmt=select(t)
    assert 'WHERE' in str(search_policy_query(stmt,cols,['name'],'a',allowed=['name']))
