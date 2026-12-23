import pytest
from types import SimpleNamespace
from unittest.mock import patch
from sqlalchemy import create_engine,Integer
from sqlalchemy.orm import Session,DeclarativeBase,Mapped,mapped_column
from pyweb.scout_batch_sync import *

class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="item"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

@pytest.fixture
def sample():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    sync=object.__new__(SearchSync)
    sync.queue=SimpleNamespace(db=SimpleNamespace(engine=e))
    sync.model=Item;sync.pk=Item.id;sync.job="sync";sync.engine=SimpleNamespace(index="items")
    with Session(e) as s,s.begin():
        s.add_all([Item(id=i) for i in (1,2,3)]);s.flush()
        yield sync,s
    e.dispose()

def allow(*a): return True
def scope(actor): return Item.id<=2

def test_selection(sample):
    assert sync_identity_selection(sample[0],[1,2])==(1,2)
    with pytest.raises(ValueError): sync_identity_selection(sample[0],[1,1])

def test_authorize(sample):
    with pytest.raises(PermissionError): sync_authorized_selection(sample[0],"u",[1],lambda *a:False)

def test_enqueue(sample):
    sync,s=sample
    with patch("pyweb.scout_batch_sync.enqueue_batch",return_value=[9]) as m:
        assert enqueue_authorized_batch(sync,s,"u",[1],allow)==[9]
        m.assert_called_once_with(sync,s,(1,))

def test_transaction(sample):
    assert sync_transaction_check(*sample) is sample[1]

def test_scope(sample):
    assert sync_scoped_identities(*sample,"u",scope,limit=1)=={"identities":(1,),"next_after":1}

def test_page(sample):
    with patch("pyweb.scout_batch_sync.enqueue_batch",return_value=[9]):
        assert enqueue_scoped_page(*sample,"u",scope,allow,limit=1)["jobs"]==(9,)

def test_plan(sample):
    assert sync_scope_plan(*sample,"u",scope,allow)["count"]==2

def test_digest(sample):
    plan=sync_scope_plan(*sample,"u",scope,allow)
    assert len(sync_plan_digest(sample[0],plan))==64

def test_confirm(sample):
    plan=sync_scope_plan(*sample,"u",scope,allow)
    with pytest.raises(ValueError): enqueue_confirmed_scope(*sample,"u",scope,allow,expected_digest="wrong")
    with patch("pyweb.scout_batch_sync.enqueue_batch",return_value=[9,10]):
        assert enqueue_confirmed_scope(*sample,"u",scope,allow,expected_digest=sync_plan_digest(sample[0],plan))["jobs"]==(9,10)

def test_records(sample):
    sync,s=sample
    with patch("pyweb.scout_batch_sync.enqueue_batch",return_value=[9]):
        assert enqueue_model_records(sync,s,"u",[s.get(Item,1)],allow)==[9]
