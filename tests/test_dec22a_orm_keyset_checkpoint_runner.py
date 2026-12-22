import pytest
from types import SimpleNamespace as N
from contextlib import nullcontext
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_keyset_checkpoint_runner import *
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="checkpoint_dec22a"
    id:Mapped[int]=mapped_column(primary_key=True)
class DB:
    def transaction(self):return nullcontext(self)
@pytest.fixture
def callbacks(monkeypatch):
    import pyweb.orm_keyset_checkpoint_runner as m
    monkeypatch.setattr(m,"batches",lambda model,s,after,size,predicates:iter([[Item(id=i) for i in range((after or 0)+1,min((after or 0)+size,3)+1)]] if (after or 0)<3 else []))
    state=[None];seen=[]
    def save(s,old,new):
        if state[0]!=old:return False
        state[0]=new;return True
    return (lambda s,rows:seen.extend(v.id for v in rows),lambda s:state[0],save),seen
def test_policy():
    with pytest.raises(ValueError):checkpoint_transaction_policy(size=0)
def test_pk():assert checkpoint_primary_key(Item)=="id"
def test_page(callbacks):assert len(checkpoint_page(Item,None,None,size=2))==2
def test_key():
    with pytest.raises(ValueError):checkpoint_page_key(Item,[Item(id=2),Item(id=1)],None)
def test_transaction(callbacks):assert checkpoint_transaction_page(DB(),Item,*callbacks[0],size=2).last_key==2
def test_run(callbacks):assert checkpoint_transaction_run(DB(),Item,*callbacks[0],size=2).processed==3 and callbacks[1]==[1,2,3]
def test_auth(callbacks):
    with pytest.raises(PermissionError):checkpoint_transaction_authorized(DB(),Item,*callbacks[0],actor=None,authorize=lambda *_:True)
def test_handler():assert checkpoint_page_handler(lambda r:r.id,lambda s,rows:rows)(None,[Item(id=1)])==(1,)
def test_report():assert checkpoint_report(CheckpointResult(2,1,2),size=2,max_pages=2)["remaining_capacity"]==2
def test_service(callbacks):assert checkpoint_transaction_service(DB(),Item,*callbacks[0],size=2)().last_key==3
