import asyncio
import pytest
from pyweb.notification_async_batch import AsyncNotificationBatch,RecipientNotification
from pyweb.notification_preference_policy import NotificationPreferences

def row(name="a",channels=("mail","sms"),message=None):
    return RecipientNotification(name,"order",{"x":1} if message is None else message,channels)

def setup(**options):
    calls=[]
    async def send(recipient,message):calls.append((recipient,message.copy()));return True
    return AsyncNotificationBatch({"mail":send,"sms":send},
       options.pop("preferences",lambda r:NotificationPreferences({"mail","sms"})),
       options.pop("authorize",lambda *a:True),**options),calls

def run(coro):return asyncio.run(coro)

def test_multiple_recipients():
    s,calls=setup();r=run(s.deliver("admin",[row(),row("b")]))
    assert len(calls)==4 and len(r["outcomes"]["a"])==2

def test_duplicate_recipient():
    s,calls=setup()
    with pytest.raises(ValueError):run(s.deliver("admin",[row(),row()]))
    assert not calls

def test_preferences():
    s,calls=setup(preferences=lambda r:NotificationPreferences({"mail"}))
    r=run(s.deliver("admin",[row()]))
    assert len(calls)==1 and r["skipped"]["a"]=={"sms":"channel_disabled"}

def test_muted_topic():
    s,calls=setup(preferences=lambda r:NotificationPreferences({"mail","sms"},{"order"}))
    r=run(s.deliver("admin",[row()]))
    assert not calls and len(r["skipped"]["a"])==2

def test_preflight_denial():
    s,calls=setup(authorize=lambda a,r,*rest:r!="b")
    with pytest.raises(PermissionError):run(s.deliver("admin",[row(),row("b")]))
    assert not calls

def test_preview():
    s,calls=setup();r=run(s.preview("admin",[row()]))
    assert len(r["deliveries"])==2 and not calls

def test_budget():
    s,calls=setup(maximum_deliveries=1)
    with pytest.raises(ValueError):run(s.deliver("admin",[row()]))
    assert not calls

def test_payload_budget():
    s,calls=setup(maximum_bytes=10)
    with pytest.raises(ValueError):run(s.deliver("admin",[row(message={"x":"long string"})]))
    assert not calls

def test_isolated_payload():
    seen=[]
    async def first(r,m):m["x"]=2;return True
    async def second(r,m):seen.append(m["x"]);return True
    s=AsyncNotificationBatch({"mail":first,"sms":second},lambda r:NotificationPreferences({"mail","sms"}),lambda *a:True)
    run(s.deliver("admin",[row()]))
    assert seen==[1]

def test_global_deadline():
    async def slow(r,m):await asyncio.sleep(10)
    s=AsyncNotificationBatch({"mail":slow,"sms":slow},lambda r:NotificationPreferences({"mail","sms"}),lambda *a:True,concurrency=1)
    r=run(s.deliver("admin",[row()],deadline=.01))
    assert [v.error_type for v in r["outcomes"]["a"]]==["DeadlineOutcomeUnknown","DeadlineNotStarted"]
