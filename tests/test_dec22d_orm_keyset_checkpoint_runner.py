from pyweb.orm_keyset_checkpoint_runner import *

def test_feature_1():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_key(Row,[N(id=1)])==1

def test_feature_2():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_validate(Row,[N(id=1),N(id=2)],0,size=2)==2

def test_feature_3():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_consume(S,Row,[N(id=1)],0,lambda *_:None,lambda *_:True).last_key==1

def test_feature_4():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_run(Row,S,lambda *_:None,lambda *_:True,size=1).processed==2

def test_feature_5():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_transaction(D,Row,lambda *_:None,lambda *_:True).processed==2

def test_feature_6():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_resume(D,Row,lambda *_:None,lambda *_:True,lambda s:1).processed==1

def test_feature_7():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_authorized(D,Row,lambda *_:None,lambda *_:True,actor=1,authorize=lambda *_:True).processed==2

def test_feature_8():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_progress(CheckpointResult(0,0,None),CheckpointResult(2,1,2))=={'processed':2,'pages':1}

def test_feature_9():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_service(D,Row,lambda *_:None,lambda *_:True)().processed==2

def test_feature_10():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class B(DeclarativeBase):pass
    class Row(B):
        __tablename__='checkpoint_rows'
        id:Mapped[int]=mapped_column(primary_key=True)
    E=create_engine('sqlite://')
    B.metadata.create_all(E)
    S=Session(E)
    S.add_all([Row(id=1),Row(id=2)])
    S.commit()
    D=N(transaction=lambda:nullcontext(S))
    assert checkpoint_page_complete(CheckpointResult(2,1,2),size=2,max_pages=2)
