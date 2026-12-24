import asyncio
import pytest
from pyweb.notification_async_fanout import AsyncDelivery,async_retry_plan,retry_async_checked

def failed(name,error="Rejected"):
    return AsyncDelivery(name,False,error)

def plan(rows,**opts):
    return async_retry_plan(rows,**{"attempt":1,"retry_errors":["Rejected","TimeoutError","DeadlineNotStarted"],**opts})

def test_known_rejection():
    assert plan([failed("mail")])["retry"]==("mail",)

def test_unknown_outcome_blocked():
    assert plan([failed("mail","TimeoutError")])["blocked"]=={"mail":"idempotency_required"}

def test_explicit_idempotency():
    assert plan([failed("mail","TimeoutError")],idempotent=["mail"])["retry"]==("mail",)

def test_not_started_can_retry():
    assert plan([failed("mail","DeadlineNotStarted")])["retry"]==("mail",)

def test_attempt_ceiling():
    assert plan([failed("mail")],attempt=3)["terminal"]==("mail",)

def test_accepted_not_retried():
    assert plan([AsyncDelivery("mail",True)])["retry"]==()

def test_duplicate_outcomes():
    with pytest.raises(ValueError):plan([failed("mail"),failed("mail")])

def test_invalid_idempotency():
    with pytest.raises(ValueError):plan([failed("mail")],idempotent=["sms"])

def test_all_authorization_before_delivery():
    calls=[]
    async def send(*a):calls.append(1);return True
    async def run():
        with pytest.raises(PermissionError):
            await retry_async_checked({"mail":send,"sms":send},1,{},[failed("mail"),failed("sms")],
                actor=1,authorize=lambda actor,r,name:name=="mail",attempt=1,retry_errors=["Rejected"])
    asyncio.run(run())
    assert calls==[]

def test_ordered_merge_and_async_policy():
    async def send(*a):return True
    async def authorize(*a):return True
    async def run():
        result=await retry_async_checked({"mail":send},1,{},[AsyncDelivery("sms",True),failed("mail")],
            actor=1,authorize=authorize,attempt=1,retry_errors=["Rejected"])
        assert result["outcomes"]==(AsyncDelivery("sms",True),AsyncDelivery("mail",True))
    asyncio.run(run())
