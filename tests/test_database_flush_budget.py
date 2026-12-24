import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.database_flush_budget import FlushBudget,FlushBudgetExceeded

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="items"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

@pytest.fixture
def s():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:yield session
    engine.dispose()

def test_cumulative_inserts(s):
    b=FlushBudget({"new":2})
    with b.transaction(s):
        s.add(Item(name="a"));s.flush()
        s.add(Item(name="b"))
    assert b.report()["used"]["new"]==2

def test_rollback_after_excess(s):
    b=FlushBudget({"new":1})
    with pytest.raises(FlushBudgetExceeded):
        with b.transaction(s):
            s.add(Item(name="a"));s.flush()
            s.add(Item(name="b"))
    assert s.scalars(select(Item)).all()==[]

def test_caught_failure_cannot_commit(s):
    b=FlushBudget({"new":0})
    with pytest.raises(FlushBudgetExceeded):
        with b.transaction(s):
            s.add(Item(name="a"))
            with pytest.raises(FlushBudgetExceeded):s.flush()
            s.expunge_all()
    assert b.report()["denied"]

def test_autoflush(s):
    b=FlushBudget({"new":0})
    with pytest.raises(FlushBudgetExceeded):
        with b.transaction(s):
            s.add(Item(name="a"))
            s.scalars(select(Item)).all()

def test_flush_count(s):
    b=FlushBudget({"new":10},maximum_flushes=1)
    with pytest.raises(FlushBudgetExceeded):
        with b.transaction(s):
            s.add(Item(name="a"));s.flush()
            s.add(Item(name="b"));s.flush()

def test_dirty_budget(s):
    with s.begin():s.add(Item(id=1,name="a"))
    b=FlushBudget({"dirty":0})
    with pytest.raises(FlushBudgetExceeded):
        with b.transaction(s):s.get(Item,1).name="b"

def test_delete_budget(s):
    with s.begin():s.add(Item(id=1,name="a"))
    with pytest.raises(FlushBudgetExceeded):
        with FlushBudget({"deleted":0}).transaction(s):s.delete(s.get(Item,1))

def test_listeners_removed(s):
    with pytest.raises(FlushBudgetExceeded):
        with FlushBudget({"new":0}).transaction(s):s.add(Item(name="a"))
    with s.begin():s.add(Item(name="b"))
    assert len(s.scalars(select(Item)).all())==1

def test_existing_transaction_rejected(s):
    with s.begin():
        with pytest.raises(RuntimeError):
            with FlushBudget({"new":1}).transaction(s):pass

def test_configuration_and_report(s):
    with pytest.raises(ValueError):FlushBudget({"new":True})
    b=FlushBudget({"new":2})
    assert b.run(s,lambda _:7)==7
    assert b.report()["remaining"]=={"new":2}
