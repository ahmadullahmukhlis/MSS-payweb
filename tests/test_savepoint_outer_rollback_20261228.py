import pytest
from sqlalchemy import create_engine,text,Column,Integer
from sqlalchemy.orm import Session,DeclarativeBase
from pyweb import orm_query_savepoint as m

def test_sqlite_release_remains_inside_outer_rollback():
    engine=create_engine("sqlite://")
    with engine.begin() as c:c.execute(text("CREATE TABLE entries (id INTEGER PRIMARY KEY)"))
    with Session(engine) as s:
        s.begin()
        m.savepoint_checked(s,lambda db:db.execute(text("INSERT INTO entries VALUES (1)")))
        s.rollback()
    with engine.connect() as c:assert c.scalar(text("SELECT count(*) FROM entries"))==0
    engine.dispose()

def test_async_callback_rejected_before_execution():
    async def invalid(s):return 1
    with Session(create_engine("sqlite://")) as s,s.begin():
        with pytest.raises(TypeError):m.execute_isolated(s,invalid)
        with pytest.raises(TypeError):m.savepoint_batch(s,[("a",lambda _:pytest.fail("not preflighted")),("b",invalid)],recover=(Exception,))

def test_admission_errors_not_recovered():
    with Session(create_engine("sqlite://")) as s:
        with pytest.raises(RuntimeError):m.savepoint_attempt(s,lambda _:1,recover=(Exception,))

def test_pending_changes_not_flushed_outside_savepoint():
    class Base(DeclarativeBase):pass
    class Entry(Base):
        __tablename__="entry"
        id=Column(Integer,primary_key=True)
    engine=create_engine("sqlite://");Base.metadata.create_all(engine)
    with Session(engine) as s,s.begin():
        entry=Entry(id=1);s.add(entry)
        with pytest.raises(RuntimeError):m.savepoint_attempt(s,lambda _:1,recover=(Exception,))
        assert entry in s.new
    engine.dispose()

def test_inventory_is_snapshot_and_rejects_malformed_names():
    rows=[["a",lambda _:1]]
    checked=m.savepoint_operations(rows);rows[0][0]="changed"
    assert checked[0][0]=="a"
    for operations in (None,{"a":lambda _:1},[("a\n",lambda _:1)]):
        with pytest.raises(ValueError):m.savepoint_operations(operations)
