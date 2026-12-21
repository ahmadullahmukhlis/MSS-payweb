from pyweb import database_session_cleanliness_contract as m
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='pending_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int]=mapped_column()
@pytest.fixture
def s():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Item(id=1,value=1));session.flush()
        obj=session.get(Item,1);obj.value=2
        session.add(Item(id=2,value=2))
        yield session
    engine.dispose()

def test_pending_new(s):
    assert m.pending_new(s)==1

def test_pending_dirty(s):
    assert m.pending_dirty(s,net_only=True)==1

def test_pending_deleted(s):
    assert m.pending_deleted(s)==0

def test_pending_category_budget(s):
    assert m.pending_category_budget(s,{'new':1,'dirty':1})=={'new':1,'dirty':1,'deleted':0}

def test_pending_category_report(s):
    assert not m.pending_category_report(s,{'dirty':0})['allowed']

def test_require_no_deletes(s):
    assert m.require_no_deletes(s)['deleted']==0

def test_require_readonly_pending(s):
    assert _readonly(s)

def test_pending_model_counts(s):
    assert m.pending_model_counts(s,Item)=={'new':1,'dirty':1,'deleted':0}

def test_require_pending_models(s):
    assert m.require_pending_models(s,[Item]) is s

def test_flush_with_budget(s):
    assert m.flush_with_budget(s,{'new':1,'dirty':1})=={'new':1,'dirty':1,'deleted':0}

def _readonly(s):
    with pytest.raises(RuntimeError): m.require_readonly_pending(s)
    s.flush()
    return m.require_readonly_pending(s)=={'new':0,'dirty':0,'deleted':0}
