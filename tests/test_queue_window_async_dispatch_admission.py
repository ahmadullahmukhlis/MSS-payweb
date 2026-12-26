import asyncio
from datetime import datetime,timedelta,timezone
from pyweb.queue_execution_window import ExecutionWindow,window_dispatch_async

def test_dispatch_admission():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    window=ExecutionWindow(now+timedelta(seconds=5),now+timedelta(seconds=10))
    calls=[]
    async def dispatch():calls.append("dispatch");return 1
    async def defer(when):calls.append(when);return 2
    assert asyncio.run(window_dispatch_async(window,now,dispatch,defer))["result"]==2
    assert asyncio.run(window_dispatch_async(window,now+timedelta(seconds=6),dispatch,defer))["result"]==1
    assert asyncio.run(window_dispatch_async(window,now+timedelta(seconds=10),dispatch,defer))["state"]=="rejected"
    assert len(calls)==2
