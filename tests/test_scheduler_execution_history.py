import pytest
from pyweb.database import Database
from pyweb.scheduler_execution_history import ScheduleExecution,ScheduleHistory

def test_history():
    db=Database("sqlite://")
    ScheduleExecution.__table__.create(db.engine)
    h=ScheduleHistory(db,clock=lambda:10)
    assert h.wrap("daily",lambda:42)()==42
    def fail():raise RuntimeError("failure")
    with pytest.raises(RuntimeError):h.wrap("daily",fail)()
    assert {r["state"] for r in h.recent("daily")}=={"completed","failed"}
