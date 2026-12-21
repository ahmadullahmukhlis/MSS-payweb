from sqlalchemy import Table,MetaData,Column,Integer,select
from pyweb.orm_query_filter_operators import filter_operators, filter_inventory, filters_from_mapping, filter_document, filter_document_query, filter_expression, apply_any_filters, apply_filter_groups, filter_allowed_operators, filter_query_policy

def test_filter_operators():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert 'eq' in filter_operators()


def test_filter_inventory():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert filter_inventory(cols,[('id','eq',1)])==(('id','eq',1),)


def test_filters_from_mapping():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert filters_from_mapping(cols,{'id':None})==(('id','is_null',True),)


def test_filter_document():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert filter_document(cols,[{'field':'id','operator':'eq','value':1}])==(('id','eq',1),)


def test_filter_document_query():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert 'WHERE' in str(filter_document_query(stmt,cols,[{'field':'id','operator':'eq','value':1}]))


def test_filter_expression():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert str(filter_expression(cols,'id','eq',1)).startswith('items.id')


def test_apply_any_filters():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert ' OR ' in str(apply_any_filters(stmt,cols,[('id','eq',1),('id','eq',2)]))


def test_apply_filter_groups():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert 'WHERE' in str(apply_filter_groups(stmt,cols,[[('id','eq',1)]]))


def test_filter_allowed_operators():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert filter_allowed_operators(cols,[('id','eq',1)],{'id':['eq']})==(('id','eq',1),)


def test_filter_query_policy():
    table=Table('items',MetaData(),Column('id',Integer));cols=table.c;stmt=select(table)
    assert 'WHERE' in str(filter_query_policy(stmt,cols,[('id','eq',1)],{'id':['eq']}))
