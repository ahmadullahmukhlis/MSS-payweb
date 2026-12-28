import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb import database_transaction_savepoint_batch as m

@pytest.fixture
def session():
    e=create_engine("sqlite://")
    with e.begin() as c:c.execute(text("CREATE TABLE items (id INTEGER PRIMARY KEY)"))
    with Session(e) as s,s.begin():yield s
    e.dispose()

def insert(s,v):s.execute(text("INSERT INTO items VALUES (:v)"),{"v":v})
def count(s):return s.scalar(text("SELECT count(*) FROM items"))

def test_bad_ratio_before_handler(session):
    with pytest.raises(ValueError):m.process_ratio_batch(session,[1],lambda *_:pytest.fail("handler"),float("nan"))
    assert count(session)==0

def test_strict_and_budgeted_preflight(session):
    for runner in (m.process_strict_batch,lambda *a,**kw:m.process_budgeted_batch(*a,maximum_rejections=0,**kw)):
        with pytest.raises(ValueError):runner(session,[1,2],lambda *_:pytest.fail("handler"),limit=1)
    assert count(session)==0

def test_selection_snapshot(session):
    selected=[1]
    def handler(s,v):selected[0]=0;insert(s,v)
    assert m.process_selected_batch(session,[1,2],selected,handler)==[{"index":1,"accepted":True}]

def test_invalid_inventory_and_async(session):
    for items in (None,{"x":1},"abc"):
        with pytest.raises(ValueError):m.process_batch(session,items,insert)
    async def invalid(*a):pass
    with pytest.raises(TypeError):m.process_batch(session,[1],invalid)
    with pytest.raises(ValueError):m.batch_selected([1],[[]])

def test_budget_rollback(session):
    with pytest.raises(RuntimeError):m.process_budgeted_batch(session,[1,1,2],insert,maximum_rejections=0)
    assert count(session)==0
    assert m.process_budgeted_batch(session,[1,1,2],insert,maximum_rejections=1)[1]["accepted"] is False
    assert count(session)==2
