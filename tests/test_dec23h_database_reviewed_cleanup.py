import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.database_reviewed_cleanup import *

class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="items"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    expired:Mapped[bool]

@pytest.fixture
def engine():
    e=create_engine("sqlite://")
    Base.metadata.create_all(e)
    with Session(e) as s,s.begin():
        s.add_all([Item(tenant=1,id=1,expired=True),Item(tenant=1,id=2,expired=False),Item(tenant=2,id=1,expired=True)])
    yield e
    e.dispose()

def scope(): return (Item.tenant==1)&Item.expired.is_(True)
def allow(*args): return True
def test_keys():
    assert len(cleanup_key_columns(Item))==2
def test_selection():
    assert cleanup_selection(Item,[(1,2)])==((1,2),)
    with pytest.raises(ValueError): cleanup_selection(Item,[(1,2)]*2)
def test_plan(engine):
    with Session(engine) as s: assert reviewed_cleanup_plan(s,Item,scope())["identities"]==((1,1),)
def test_filter(engine):
    with Session(engine) as s: assert len(s.scalars(select(Item).where(cleanup_identity_filter(Item,[(1,1)]))).all())==1
def test_authorize():
    with pytest.raises(PermissionError): cleanup_authorize_plan(Item,[(1,1)],actor="u",authorize=lambda *a:False)
def test_verify(engine):
    with Session(engine) as s,pytest.raises(RuntimeError): cleanup_verify_plan(s,Item,scope(),[(2,1)])
def test_delete_rollback(engine):
    with Session(engine) as s:
        s.begin()
        assert cleanup_delete_reviewed(s,Item,scope(),[(1,1)],actor="u",authorize=allow,confirmed=True)==1
        s.rollback()
    with Session(engine) as s: assert s.get(Item,(1,1)) is not None
def test_execute(engine):
    with Session(engine) as s,s.begin():
        assert cleanup_execute_reviewed(s,Item,scope(),[(1,1)],actor="u",authorize=allow,confirmed=True)==1
    with Session(engine) as s:
        assert s.get(Item,(1,1)) is None and s.get(Item,(2,1)) is not None
def test_report():
    assert cleanup_review_report({"identities":((1,1),),"truncated":False})["selected"]==1
def test_changes():
    assert cleanup_plan_changes(Item,[(1,1)],[(2,1)])["added"]==((2,1),)
def test_partial_failure(engine):
    with Session(engine) as s,s.begin():
        with pytest.raises(RuntimeError): cleanup_delete_reviewed(s,Item,scope(),[(1,1),(2,1)],actor="u",authorize=allow,confirmed=True)
    with Session(engine) as s: assert s.get(Item,(1,1)) is not None
