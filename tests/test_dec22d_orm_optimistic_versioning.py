from pyweb.orm_optimistic_versioning import *

def test_feature_1():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_update_contract(Row,['name'])['allowed']==('name',)

def test_feature_2():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_current(S,Row,1,C)==0

def test_feature_3():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_require(S,Row,1,0,C)==0

def test_feature_4():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert len(versioned_batch_inventory(R,C))==1

def test_feature_5():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_batch_apply(S,Row,R,C)=={1:1}

def test_feature_6():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_batch_preflight(S,Row,R,C)==()

def test_feature_7():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_batch_transaction(D,Row,R,C)=={1:1}

def test_feature_8():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_batch_authorized(S,Row,R,C,actor=1,authorize=lambda *_:True)=={1:1}

def test_feature_9():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_batch_report(S,Row,R,C)['ready']

def test_feature_10():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='versioned_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
        version:Mapped[int]
        name:Mapped[str]
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add(Row(id=1,version=0,name='old'))
    S.commit()
    C=versioned_update_contract(Row,['name'])
    R=[{'identity':1,'version':0,'changes':{'name':'new'}}]
    D=N(transaction=lambda:nullcontext(S))
    assert versioned_batch_service(D,Row,C)(R)=={1:1}
