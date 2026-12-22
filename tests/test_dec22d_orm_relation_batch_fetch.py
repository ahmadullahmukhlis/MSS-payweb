from pyweb.orm_relation_batch_fetch import *

def test_feature_1():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_identity_inventory([1,2])==(1,2)

def test_feature_2():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert len(related_projection_columns(T,T.c.parent,['id','parent']))==2

def test_feature_3():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_projected_fetch(C,T,T.c.parent,[1],['id','parent'])==({'id':1,'parent':1},)

def test_feature_4():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_group_rows([{'parent':1}],[1,2],'parent')[2]==()

def test_feature_5():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_projected_groups(C,T,T.c.parent,[1,2],['id','parent'])[2]==()

def test_feature_6():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_group_counts({1:(),2:({'id':1},)})=={1:0,2:1}

def test_feature_7():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_group_require_one({1:({'id':1},)})=={1:{'id':1}}

def test_feature_8():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_projected_authorized(C,T,T.c.parent,[1],['id','parent'],actor=1,authorize=lambda *_:True)[1][0]['id']==1

def test_feature_9():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_group_report({1:(),2:({'id':1},)})['empty']==(1,)

def test_feature_10():
    from sqlalchemy import Table,Column,Integer,MetaData,create_engine
    M=MetaData()
    T=Table('related',M,Column('id',Integer,primary_key=True),Column('parent',Integer))
    E=create_engine('sqlite://')
    M.create_all(E)
    C=E.connect()
    C.execute(T.insert(),{'id':1,'parent':1})
    assert related_group_require_budget({1:()},0)=={1:()}
