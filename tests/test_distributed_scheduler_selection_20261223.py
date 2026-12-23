
import pytest
from pyweb.database import Database
from pyweb.distributed import DistributedScheduler,Lease

def test_schedule_selection():
    db=Database("sqlite://")
    Lease.__table__.create(db.engine)
    try:
        schedule=DistributedScheduler(db)
        seen=[]
        schedule.register_many({"task.a":(10,lambda:seen.append("a")),"task.b":(10,lambda:seen.append("b"))})
        schedule.every_minutes("minutes",2,lambda:None)
        schedule.every_hours("hours",1,lambda:None)
        assert schedule.require_names(["task.a"])==("task.a",)
        assert schedule.names_under("task.")==("task.a","task.b")
        assert schedule.interval("minutes")==120
        assert schedule.interval("hours")==3600
        assert schedule.slots(["task.a"],21)=={"task.a":2}
        assert schedule.next_slots(["task.a"],21)=={"task.a":30}
        assert schedule.claim_key("task.a",21)=="schedule:task.a:2"
        assert schedule.tick_selected(["task.a"],now=21)==["task.a"]
        assert schedule.tick_prefix("task.",now=21)==["task.b"]
        assert seen==["a","b"]
        assert schedule.tick_prefix("task.",now=21)==[]
        with pytest.raises(LookupError):
            schedule.require_names(["missing"])
    finally:
        db.dispose()
