import asyncio
from datetime import datetime,timezone,timedelta
from pyweb.scheduler_clock_window_policy import utc_window_union_async_task

def test_admission():
    calls=[]
    async def task():calls.append("run");return True
    async def skip(instant):calls.append("skip");return False
    now=datetime(2026,1,1,9,tzinfo=timezone.utc)
    windows=[{"start_hour":9,"end_hour":10}]
    assert asyncio.run(utc_window_union_async_task(task,windows,timedelta(minutes=10),clock=lambda:now,on_skip=skip)()) is True
    assert asyncio.run(utc_window_union_async_task(task,windows,timedelta(hours=2),clock=lambda:now,on_skip=skip)()) is False
    assert calls==["run","skip"]
