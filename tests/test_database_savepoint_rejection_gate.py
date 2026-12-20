import pytest
from sqlalchemy import create_engine,Integer,select
from sqlalchemy.orm import DeclarativeBase,Session,Mapped,mapped_column
from pyweb.database_savepoint_rejection_gate import gated_batch,BatchRejected
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='items'
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
@pytest.fixture
def session():
    e=create_engine('sqlite://')
    Base.metadata.create_all(e)
    with Session(e) as s:
        with s.begin():
            s.add(Item(id=1)); s.flush()
            yield s
    e.dispose()
def insert(s,item): s.add(Item(id=item))
def ids(s): return list(s.scalars(select(Item.id).order_by(Item.id)))

def test_all_accepted(session):
    assert gated_batch(session,[2,3],insert).accepted==2

def test_allowed_rejection(session):
    r=gated_batch(session,[1,2],insert,max_rejected=1)
    assert (r.accepted,r.rejected)==(1,1)

def test_threshold_rollback(session):
    with pytest.raises(BatchRejected): gated_batch(session,[2,1,3],insert)
    assert ids(session)==[1]

def test_prior_work_preserved(session):
    session.add(Item(id=9)); session.flush()
    with pytest.raises(BatchRejected): gated_batch(session,[2,1],insert)
    assert ids(session)==[1,9]

def test_report_rows(session):
    assert gated_batch(session,[1,2],insert,max_rejected=1).rows==((0,False),(1,True))

def test_exception_report(session):
    with pytest.raises(BatchRejected) as e: gated_batch(session,[1],insert)
    assert e.value.report.rejected==1

def test_empty_batch(session):
    assert gated_batch(session,[],insert).accepted==0

def test_input_limit(session):
    with pytest.raises(ValueError): gated_batch(session,[2,3],insert,limit=1)
    assert ids(session)==[1]

def test_bad_threshold(session):
    with pytest.raises(ValueError): gated_batch(session,[],insert,limit=1,max_rejected=2)

def test_unexpected_handler_error(session):
    def fail(s,v): raise RuntimeError('handler')
    with pytest.raises(RuntimeError,match='handler'): gated_batch(session,[2],fail)
    assert ids(session)==[1]
