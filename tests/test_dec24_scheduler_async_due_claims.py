import asyncio
from datetime import datetime,timedelta,timezone
import pytest
from pyweb.scheduler_run_key import run_identity,run_identity_dispatch_async,scheduled_run_key

NOW=datetime(2026,1,1,tzinfo=timezone.utc)
ROWS=[run_identity("job",NOW-timedelta(seconds=i)) for i in (0,1,2)]

def test_due_order_and_claim_skip():
    async def run():
        calls=[]
        async def claim(key):
            calls.append(("claim",key))
            return key!=ROWS[1]["key"]
        async def dispatch(row):
            calls.append(("dispatch",row["key"]))
            return 42
        result=await run_identity_dispatch_async(ROWS,[],NOW,claim,dispatch)
        assert [v["key"] for v in result["results"]]==[r["key"] for r in reversed(ROWS)]
        assert [v["status"] for v in result["results"]]==["submitted","unclaimed","submitted"]
        assert ("dispatch",ROWS[1]["key"]) not in calls
    asyncio.run(run())

def test_completed_and_future_excluded():
    async def run():
        future=run_identity("job",NOW+timedelta(seconds=1))
        result=await run_identity_dispatch_async([*ROWS,future],[ROWS[2]["key"]],NOW,lambda k:True,lambda r:r["key"],maximum=1)
        assert result["results"][0]["key"]==ROWS[1]["key"]
        assert result["remaining"]==1
    asyncio.run(run())

def test_unknown_submission_not_retried():
    async def run():
        seen=[]
        async def dispatch(row):
            seen.append(row["key"])
            raise TimeoutError()
        report=await run_identity_dispatch_async(ROWS,[],NOW,lambda k:True,dispatch)
        assert len(seen)==1
        assert report["results"][0]["status"]=="unknown"
        assert report["remaining"]==2
    asyncio.run(run())

def test_continue_and_observer():
    async def run():
        seen=[]
        def dispatch(row):
            if row["key"]==ROWS[2]["key"]:
                raise RuntimeError()
            return "ok"
        result=await run_identity_dispatch_async(ROWS,[],NOW,lambda k:True,dispatch,stop_on_unknown=False,on_outcome=seen.append)
        assert len(seen)==3
        assert result["remaining"]==0
        assert seen[0]["error_type"]=="RuntimeError"
    asyncio.run(run())

def test_invalid_claim_and_clock():
    with pytest.raises(TypeError):
        asyncio.run(run_identity_dispatch_async(ROWS,[],NOW,lambda k:1,lambda r:pytest.fail("not claimed")))
    with pytest.raises(ValueError):
        scheduled_run_key("job",None)

def test_cancellation_propagates():
    async def dispatch(row):
        raise asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(run_identity_dispatch_async(ROWS,[],NOW,lambda k:True,dispatch))
