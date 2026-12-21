from sqlalchemy import Table,MetaData,Column,Integer,String,select
from pyweb.orm_query_sort_application import sort_inventory, parse_sort, sort_document, sort_request, sort_allowed, sort_with_default, reverse_sort, stable_sort_fields, sort_to_parameter, sort_policy_query

def test_sort_inventory():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert sort_inventory(cols,[('id',False)])==(('id',False),)


def test_parse_sort():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert parse_sort(cols,'-id,name')==(('id',True),('name',False))


def test_sort_document():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert sort_document(cols,[{'field':'id','descending':True}])==(('id',True),)


def test_sort_request():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert 'id DESC' in str(sort_request(stmt,cols,'-id'))


def test_sort_allowed():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert sort_allowed(cols,[('id',True)],['id'])==(('id',True),)


def test_sort_with_default():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert sort_with_default(cols,[],[('id',False)])==(('id',False),)


def test_reverse_sort():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert reverse_sort(cols,[('id',True)])==(('id',False),)


def test_stable_sort_fields():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert stable_sort_fields(cols,[('name',False)],'id')==(('name',False),('id',False))


def test_sort_to_parameter():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert sort_to_parameter(cols,[('id',True)])=='-id'


def test_sort_policy_query():
    t=Table('items',MetaData(),Column('id',Integer),Column('name',String));cols=t.c;stmt=select(t)
    assert 'id ASC' in str(sort_policy_query(stmt,cols,'',allowed=['id'],default=[('id',False)]))
