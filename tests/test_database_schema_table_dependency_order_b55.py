import pytest
from sqlalchemy import MetaData,Table,Column,Integer,ForeignKey
from pyweb.database_schema_table_dependency_order import dependency_order as order
def table(m,name,*parents):
    return Table(name,m,Column('id',Integer,primary_key=True),*(Column('ref'+str(i),Integer,ForeignKey(p)) for i,p in enumerate(parents)))

def test_contract_1():
    assert order(MetaData())==[]

def test_contract_2():
    m=MetaData();table(m,'b');table(m,'a');assert order(m)==['a','b']

def test_contract_3():
    m=MetaData();table(m,'a','z.id');table(m,'z');assert order(m)==['z','a']

def test_contract_4():
    m=MetaData();table(m,'c','b.id');table(m,'b','a.id');table(m,'a');assert order(m)==['a','b','c']

def test_contract_5():
    m=MetaData();table(m,'c','a.id','b.id');table(m,'b');table(m,'a');assert order(m)==['a','b','c']

def test_contract_6():
    m=MetaData();table(m,'a','a.id');assert order(m)==['a']

def test_contract_7():
    m=MetaData();table(m,'a','b.id');table(m,'b','a.id')
    with pytest.raises(ValueError):order(m)

def test_contract_8():
    m=MetaData();Table('a',m,Column('id',Integer,primary_key=True),Column('b',Integer,ForeignKey('b.id',use_alter=True)));table(m,'b','a.id');assert order(m)==['a','b']

def test_contract_9():
    m=MetaData();table(m,'a');table(m,'b')
    with pytest.raises(ValueError):order(m,max_tables=1)

def test_contract_10():
    with pytest.raises(ValueError):order(MetaData(),max_tables=True)
