import asyncio
import pytest
from pyweb.event_dispatch_report import async_dispatch_report,async_outcome_retry_report

def test_async_retry():
    calls=[]
    async def bad(payload):
        calls.append(("bad",payload))
        raise RuntimeError("failure")
    def good(payload):calls.append(("good",payload))
    async def run():
        initial=await async_dispatch_report([("bad",bad),("good",good)],5)
        assert not initial[0].succeeded and initial[1].succeeded
        result=await async_outcome_retry_report({"bad":good,"good":good},5,initial)
        assert result["summary"]["succeeded"]==2
        assert len(result["retried"])==1
    asyncio.run(run())
    assert calls==[("bad",5),("good",5),("good",5)]

def test_duplicate_rejected_before_execution():
    calls=[]
    with pytest.raises(ValueError):
        asyncio.run(async_dispatch_report([("x",calls.append),("x",calls.append)],1))
    assert not calls
