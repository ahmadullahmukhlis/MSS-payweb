import asyncio
from datetime import datetime,time,timezone,timedelta
from pyweb.notification_quiet_hours import QuietHours,async_quiet_delivery_dispatch

def test_quiet_dispatch():
    policy=QuietHours(time(22),time(7),"UTC")
    midnight=datetime(2026,1,1,tzinfo=timezone.utc)
    calls=[]
    async def send():
        calls.append("send")
        return "sent"
    async def defer(when):
        calls.append(when)
        return "deferred"
    expired=asyncio.run(async_quiet_delivery_dispatch(policy,midnight,send,defer,deadline=midnight+timedelta(hours=1)))
    assert expired["state"]=="expired" and not calls
    pending=asyncio.run(async_quiet_delivery_dispatch(policy,midnight,send,defer))
    assert pending["state"]=="deferred" and pending["deliver_at"].hour==7
    ready=asyncio.run(async_quiet_delivery_dispatch(policy,midnight+timedelta(hours=12),send,defer))
    assert ready["result"]=="sent"
