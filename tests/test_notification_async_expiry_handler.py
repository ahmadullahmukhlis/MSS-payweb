import asyncio
from datetime import datetime,timedelta,timezone
from pyweb.notification_expiration_policy import NotificationExpiry,async_expiry_due_handler

def test_rechecks_expiry():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    times=iter([start,start+timedelta(seconds=10)])
    async def clock():return next(times)
    calls=[]
    async def send(value):
        calls.append(value)
        return value
    execute=async_expiry_due_handler(NotificationExpiry(start,timedelta(seconds=10)),clock,send)
    assert asyncio.run(execute("a"))=={"sent":True,"result":"a"}
    assert asyncio.run(execute("b"))=={"sent":False}
    assert calls==["a"]
