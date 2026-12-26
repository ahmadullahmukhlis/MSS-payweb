import asyncio
from datetime import datetime,timezone,date
import pytest
from pyweb.scheduler_calendar_exclusions import CalendarGuard,calendar_policy_run_async,calendar_async_task

def test_calendar_async():
    instant=datetime(2026,1,1,tzinfo=timezone.utc)
    calls=[]
    async def callback():
        calls.append(1)
        return "done"
    async def clock():return instant
    guard=CalendarGuard(callback,clock=clock)
    assert asyncio.run(calendar_async_task(guard)())=="done"
    denied=CalendarGuard(callback,excluded=[date(2026,1,1)],clock=clock)
    assert asyncio.run(calendar_async_task(denied)()) is None
    with pytest.raises(RuntimeError):asyncio.run(calendar_policy_run_async(denied,instant))
    assert calls==[1]
