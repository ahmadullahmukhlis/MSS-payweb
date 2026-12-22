from pyweb import database_transactional_outbox_cleanup as m
from sqlalchemy import create_engine,Integer,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='items'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
@pytest.fixture
def s():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add_all([Item(id=1),Item(id=2)]);session.flush();yield session
    finally: engine.dispose()

def test_cleanup_identity_plan(s):
    assert m.cleanup_identity_plan(s,Item,Item.id>0)==(1,2)

def test_cleanup_validate_identities(s):
    assert m.cleanup_validate_identities([1,2])==(1,2)

def test_cleanup_confirmed_identities(s):
    assert m.cleanup_confirmed_identities(s,Item,Item.id>0,[1],confirmed=True)['deleted']==1

def test_cleanup_require_identities(s):
    assert m.cleanup_require_identities(s,Item,Item.id>0,[1],confirmed=True)['deleted']==1

def test_cleanup_authorized_identities(s):
    assert m.cleanup_authorized_identities(s,Item,Item.id>0,[1],actor=1,authorize=lambda *v:True,confirmed=True)['deleted']==1

def test_cleanup_plan_difference(s):
    assert m.cleanup_plan_difference([1,2],[2])['removed']==(1,)

def test_cleanup_require_plan(s):
    assert m.cleanup_require_plan(s,Item,Item.id>0,[1,2])==(1,2)

def test_cleanup_execute_plan(s):
    assert m.cleanup_execute_plan(s,Item,Item.id>0,[1,2],confirmed=True)['deleted']==2

def test_cleanup_plan_report(s):
    assert m.cleanup_plan_report(s,Item,Item.id>0,limit=1)['full']

def test_cleanup_require_deletion_budget(s):
    assert m.cleanup_require_deletion_budget([{'selected':1,'deleted':1}],1)['deleted']==1

def test_mismatch_rollback(s):
    with pytest.raises(RuntimeError): m.cleanup_require_identities(s,Item,Item.id>0,[1,3],confirmed=True)
    assert len(list(s.scalars(select(Item))))==2
