import asyncio
import pytest
from pyweb.notification_async_batch import AsyncNotificationBatch,RecipientNotification
from pyweb.notification_preference_policy import NotificationPreferences

def row(recipient="a",channels=("mail","sms")):
    return RecipientNotification(recipient,"orders",{"order":1},channels)

def run(coro):return asyncio.run(coro)

async def send(*a):return True

def service(auth=lambda *a:True,prefs=lambda r:NotificationPreferences({"mail"})):
    return AsyncNotificationBatch({"mail":send,"sms":send},prefs,auth)

def test_muted_channel_cannot_bypass_policy():
    s=service(auth=lambda a,r,n,t:n=="mail")
    with pytest.raises(PermissionError):run(s.preview("actor",[row()]))

def test_no_preference_read_on_denial():
    s=service(auth=lambda a,r,n,t:r!="b",prefs=lambda r:pytest.fail("Private preference read"))
    with pytest.raises(PermissionError):run(s.preview("actor",[row(),row("b")]))

def test_authorize_every_channel_first():
    calls=[]
    def auth(a,r,n,t):calls.append((r,n));return True
    def prefs(r):
        assert len(calls)==4
        return NotificationPreferences({"mail"})
    s=service(auth,prefs)
    assert len(run(s.preview("actor",[row(),row("b")]))["deliveries"])==2

def test_reject_empty_channels():
    with pytest.raises(ValueError):run(service().preview("actor",[row(channels=())]))

def test_reject_implicit_all():
    with pytest.raises(ValueError):run(service().preview("actor",[row(channels=None)]))

def test_immutable_channel_registry():
    s=service()
    with pytest.raises(TypeError):s.channels["mail"]=send

def test_registry_pinned_during_preflight():
    sent=[]
    async def original(*a):sent.append("original");return True
    async def replacement(*a):sent.append("replacement");return True
    async def auth(*a):
        s.channels={"mail":replacement}
        return True
    s=AsyncNotificationBatch({"mail":original},lambda r:NotificationPreferences({"mail"}),auth)
    run(s.deliver("actor",[row(channels=("mail",))]))
    assert sent==["original"]

def test_preflight_timeout_no_send():
    async def auth(*a):await asyncio.sleep(10)
    s=service(auth)
    with pytest.raises(TimeoutError):run(s.deliver("actor",[row()],preflight_timeout=.01))

def test_preference_timeout():
    async def prefs(r):await asyncio.sleep(10)
    with pytest.raises(TimeoutError):run(service(prefs=prefs).preview("actor",[row()],preflight_timeout=.01))

def test_timeout_suppression_is_denied():
    async def auth(*a):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:return True
    with pytest.raises(TimeoutError):
        run(service(auth).preview("actor",[row(channels=("mail",))],preflight_timeout=.01))
