import pytest
from pyweb.services import Scheduler


@pytest.mark.parametrize("clock",[10**1000,-10**1000,True,float("inf"),float("nan")])
def test_scheduler_rejects_invalid_clock_without_mutation(clock):
    scheduler=Scheduler()
    calls=[]
    callback=lambda:calls.append(1)
    scheduler.every(10,callback)
    before=scheduler.inventory()
    for invoke in (
        lambda:scheduler.tick(now=clock),
        lambda:scheduler.tick_bounded(now=clock),
        lambda:scheduler.schedule_after(10,callback,now=clock),
        lambda:scheduler.defer(callback,clock),
        lambda:scheduler.delay_until(callback,now=clock,seconds=1),
        lambda:scheduler.due_callbacks(clock),
        lambda:scheduler.due_count(clock),
        lambda:scheduler.seconds_until_next(clock),
    ):
        with pytest.raises(ValueError):invoke()
        assert scheduler.inventory()==before
        assert calls==[]
    assert scheduler.due_count(0)==1
    assert scheduler.defer(callback,10)==1
    assert scheduler.seconds_until_next(0)==10
