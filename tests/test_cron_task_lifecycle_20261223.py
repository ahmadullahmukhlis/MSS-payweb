from datetime import datetime, timezone
import pytest
from pyweb.cron import CronScheduler

def test_cron_lifecycle():
    scheduler=CronScheduler(object())
    callback=lambda:None
    scheduler.cron("first","0 * * * *",callback)
    assert scheduler.has("first")
    assert scheduler.names()==("first",)
    assert scheduler.count()==1
    assert scheduler.task_info("first")["timezone"]=="UTC"
    scheduler.reschedule("first","30 * * * *")
    assert scheduler.selected_due_tasks(datetime(2026,1,1,0,30,tzinfo=timezone.utc),["first"])==("first",)
    other=lambda:1
    scheduler.replace_callback("first",other)
    assert scheduler.tasks["first"].callback is other
    assert scheduler.register_many([dict(name="second",expression="* * * * *",callback=callback)])==1
    with pytest.raises(ValueError):
        scheduler.register_many([dict(name="third",expression="* * * * *",callback=callback),dict(name="first",expression="* * * * *",callback=callback)])
    assert not scheduler.has("third")
    assert scheduler.forget("second")
    assert not scheduler.forget("second")
    scheduler.clear()
    assert scheduler.count()==0
