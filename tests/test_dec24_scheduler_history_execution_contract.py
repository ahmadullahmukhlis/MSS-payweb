from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.scheduler_execution_history import ScheduleHistory,ScheduleExecution

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        ScheduleExecution.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as session,session.begin():
            yield session

def test_async_callback_not_marked_successful():
    history=ScheduleHistory(DB(),clock=lambda:100)
    async def callback():
        return 1
    with pytest.raises(TypeError):
        history.wrap("task",callback)()
    assert history.counts("task")=={"failed":1}
    assert history.latest("task")["finished"]==100

def test_awaitable_factory_not_marked_successful():
    history=ScheduleHistory(DB(),clock=lambda:100)
    async def callback():
        return 1
    with pytest.raises(TypeError):
        history.wrap("task",lambda:callback())()
    assert history.latest("task")["state"]=="failed"

def test_sync_callback_returns_original_result():
    history=ScheduleHistory(DB(),clock=lambda:100)
    assert history.wrap("task",lambda:42)()==42
    assert history.counts("task")=={"completed":1}

def test_stale_filter_before_limit_and_name_scope():
    db=DB()
    history=ScheduleHistory(db,clock=lambda:1000)
    with db.transaction() as session:
        session.add_all([ScheduleExecution(id=str(i),name="task",state="running",started=999) for i in range(5)])
        session.add_all([ScheduleExecution(id="older",name="task",state="running",started=100),
                         ScheduleExecution(id="other",name="other",state="running",started=200),
                         ScheduleExecution(id="done",name="task",state="completed",started=200,finished=300)])
    assert [v["id"] for v in history.stale_running("task",age_seconds=100,limit=1)]==["older"]

def test_invalid_limit_and_negative_cutoff():
    history=ScheduleHistory(DB(),clock=lambda:100)
    assert history.stale_running("task",age_seconds=200)==()
    with pytest.raises(ValueError):
        history.stale_running("task",age_seconds=200,limit=True)
