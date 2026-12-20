import pytest
from sqlalchemy import MetaData,Table,Column,Integer,CheckConstraint,UniqueConstraint
from pyweb.database_model_constraint_naming_audit import unnamed_constraints as unnamed,duplicate_constraint_names as duplicates
def setup():
    m=MetaData();Table('a',m,Column('id',Integer,primary_key=True),CheckConstraint('id>0'))
    return m
def named(m,name,table,schema=None):
    return Table(table,m,Column('id',Integer),CheckConstraint('id>0',name=name),schema=schema)

def test_contract_1():
    assert unnamed(setup())==[('a','CheckConstraint')]

def test_contract_2():
    assert unnamed(setup(),include_primary_keys=True)==[('a','CheckConstraint'),('a','PrimaryKeyConstraint')]

def test_contract_3():
    assert duplicates(setup())=={}

def test_contract_4():
    m=MetaData();named(m,'ck','a');assert unnamed(m)==[]

def test_contract_5():
    m=MetaData();named(m,'ck','a');named(m,'ck','b');assert duplicates(m)=={('','ck'):['a','b']}

def test_contract_6():
    m=MetaData();named(m,'ck','a','x');named(m,'ck','b','y');assert duplicates(m)=={}

def test_contract_7():
    m=MetaData();named(m,'ck','b');named(m,'ck','a');assert duplicates(m)[('','ck')]==['a','b']

def test_contract_8():
    m=MetaData();Table('a',m,Column('id',Integer),UniqueConstraint('id'));assert unnamed(m)==[('a','UniqueConstraint')]

def test_contract_9():
    with pytest.raises(ValueError):unnamed(setup(),include_primary_keys=1)

def test_contract_10():
    with pytest.raises(ValueError):duplicates(None)
