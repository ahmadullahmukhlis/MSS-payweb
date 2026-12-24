import asyncio
import pytest
from pyweb.mail_recipient_batch_plan import recipient_async_dispatch_batches,recipient_checkpoint

ROWS=["a@example.com","b@example.com","c@example.com"]

def test_all_pending_authorized_before_dispatch():
    async def run():
        calls=[]
        async def authorize(address):
            calls.append(("authorize",address))
            return True
        async def dispatch(batch):
            calls.append(("dispatch",batch))
            return len(batch)
        result=await recipient_async_dispatch_batches(ROWS,authorize=authorize,dispatch=dispatch,size=2)
        assert calls==[("authorize",v) for v in ROWS]+[("dispatch",tuple(ROWS[:2])),("dispatch",tuple(ROWS[2:]))]
        assert result["results"]==(2,1)
        assert result["checkpoint"]["offset"]==3
    asyncio.run(run())

def test_denial_never_dispatches():
    with pytest.raises(PermissionError):
        asyncio.run(recipient_async_dispatch_batches(ROWS,authorize=lambda v:v!=ROWS[-1],
            dispatch=lambda b:pytest.fail("Unexpected dispatch"),size=1))

def test_resume_only_remaining():
    async def run():
        seen=[]
        result=await recipient_async_dispatch_batches(ROWS,authorize=lambda v:True,
            dispatch=lambda b:seen.extend(b),checkpoint=recipient_checkpoint(ROWS,1),size=1)
        assert seen==ROWS[1:]
        assert result["checkpoint"]["offset"]==3
    asyncio.run(run())

def test_ambiguous_failure_does_not_advance_or_retry():
    async def run():
        calls=[]
        checkpoints=[]
        async def dispatch(batch):
            calls.append(batch)
            if batch==(ROWS[1],):
                raise TimeoutError("Unknown delivery")
            return True
        with pytest.raises(TimeoutError):
            await recipient_async_dispatch_batches(ROWS,authorize=lambda v:True,dispatch=dispatch,
                size=1,on_checkpoint=checkpoints.append)
        assert calls==[(ROWS[0],),(ROWS[1],)]
        assert [c["offset"] for c in checkpoints]==[1]
    asyncio.run(run())

def test_invalid_checkpoint_precedes_dispatch():
    with pytest.raises(ValueError):
        asyncio.run(recipient_async_dispatch_batches(ROWS,authorize=lambda v:True,
            dispatch=lambda b:pytest.fail("Unexpected dispatch"),checkpoint=recipient_checkpoint(ROWS[::-1])))

def test_nonboolean_authorization_rejected():
    with pytest.raises(TypeError):
        asyncio.run(recipient_async_dispatch_batches(ROWS,authorize=lambda v:1,
            dispatch=lambda b:pytest.fail("Unexpected dispatch")))
