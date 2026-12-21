from sqlalchemy import create_engine,Table,MetaData,Column,Integer,String,select
from sqlalchemy.orm import Session
from pyweb.orm_query_column_pluck import pluck_first, pluck_unique, pluck_nonnull, pluck_pairs, pluck_transform, pluck_count_values, pluck_require_one, pluck_group, pluck_allowed, pluck_report

def test_pluck_first():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_first(s,stmt,t.c.name)=='a'


def test_pluck_unique():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_unique(s,stmt,t.c.name)==['a','b']


def test_pluck_nonnull():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_nonnull(s,stmt,t.c.name)==['a','b']


def test_pluck_pairs():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_pairs(s,stmt,t.c.id,t.c.name)==[(1,'a'),(2,'b')]


def test_pluck_transform():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_transform(s,stmt,t.c.name,str.upper)==['A','B']


def test_pluck_count_values():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_count_values(s,stmt,t.c.name)=={'a':1,'b':1}


def test_pluck_require_one():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_require_one(s,stmt.where(t.c.id==1),t.c.name)=='a'


def test_pluck_group():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_group(s,stmt,t.c.name,t.c.id)=={1:['a'],2:['b']}


def test_pluck_allowed():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_allowed(s,stmt,t.c,'name',allowed=['name'])==['a','b']


def test_pluck_report():
    engine=create_engine('sqlite://');t=Table('items',MetaData(),Column('id',Integer),Column('name',String));t.metadata.create_all(engine)
    with engine.begin() as connection: connection.execute(t.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'}])
    s=Session(engine);stmt=select(t).order_by(t.c.id)
    assert pluck_report(s,stmt,t.c.name)['count']==2
