import pytest
from sqlalchemy import Integer,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from sqlalchemy import create_engine
from pyweb.orm_keyset_checkpoint_runner import run_checkpointed
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='items'
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    @classmethod
    def query(cls,session): return Query()
class Query:
    def __init__(self): self.statement=select(Item)
    def filter(self,*criteria): self.statement=self.statement.where(*criteria); return self
    def _select(self): return self.statement
@pytest.fixture
def session():
    e=create_engine('sqlite://')
    Base.metadata.create_all(e)
    with Session(e) as s:
        s.add_all([Item(id=i) for i in range(1,6)]);s.commit()
        yield s
    e.dispose()
def run(session,**kw):
    opts=dict(handler=lambda rows:None,checkpoint=lambda key:None,size=2)
    opts.update(kw)
    return run_checkpointed(Item,session,**opts)

def test_all_rows(session):
    assert run(session).processed==5

def test_page_count(session):
    assert run(session).pages==3

def test_last_key(session):
    assert run(session).last_key==5

def test_page_limit(session):
    assert run(session,max_pages=1).processed==2

def test_resume(session):
    assert run(session,after=2).processed==3

def test_empty_resume(session):
    assert run(session,after=5).last_key==5 and run(session,after=5).pages==0

def test_predicates(session):
    assert run(session,predicates=(Item.id>=4,)).processed==2

def test_ordered_callbacks(session):
    seen=[]
    run(session,handler=lambda rows:seen.append(tuple(r.id for r in rows)),checkpoint=lambda k:seen.append(k))
    assert seen==[(1,2),2,(3,4),4,(5,),5]

def test_handler_failure_no_checkpoint(session):
    seen=[]
    with pytest.raises(RuntimeError): run(session,handler=lambda rows:(_ for _ in ()).throw(RuntimeError()),checkpoint=seen.append)
    assert seen==[]

def test_invalid_page_budget(session):
    with pytest.raises(ValueError): run(session,max_pages=0)
