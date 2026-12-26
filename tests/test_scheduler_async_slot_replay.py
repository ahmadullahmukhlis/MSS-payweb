import asyncio
from datetime import datetime,timezone,timedelta
import pytest
from pyweb.scheduler_interval_alignment import slot_checkpoint,slot_checkpoint_replay_async

def test_replay_and_failure():
    base=datetime(2026,1,1,tzinfo=timezone.utc)
    interval=timedelta(seconds=10)
    checkpoint=slot_checkpoint(base,interval,0)
    saves=[]
    calls=[]
    async def handler(instant):calls.append(instant)
    async def save(document):saves.append(document)
    result=asyncio.run(slot_checkpoint_replay_async(checkpoint,base+2*interval,handler,save))
    assert calls==[base+interval,base+2*interval]
    assert result==slot_checkpoint(base,interval,2)
    assert len(saves)==2
    async def fail(instant):raise RuntimeError("failure")
    with pytest.raises(RuntimeError):
        asyncio.run(slot_checkpoint_replay_async(checkpoint,base+interval,fail,save))
    assert len(saves)==2
