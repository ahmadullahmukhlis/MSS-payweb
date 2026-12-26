import asyncio
from datetime import datetime,timedelta,timezone
from pyweb.event_delivery_attempt import DeliveryAttempt,attempt_budget_policy,async_attempt_budget_dispatch

def test_async_retry_budget():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    attempts=[DeliveryAttempt(1,start,False)]
    policy=attempt_budget_policy()
    calls=[]
    async def dispatch(number):
        calls.append(number)
        return number
    waiting=asyncio.run(async_attempt_budget_dispatch(attempts,start,policy,dispatch))
    assert waiting["state"]=="waiting" and not waiting["dispatched"] and not calls
    ready=asyncio.run(async_attempt_budget_dispatch(attempts,start+timedelta(seconds=2),policy,dispatch))
    assert ready["dispatched"] and ready["result"]==2
    exhausted=asyncio.run(async_attempt_budget_dispatch(attempts,start+timedelta(seconds=400),policy,dispatch))
    assert exhausted["state"]=="exhausted" and calls==[2]
