import asyncio
import pytest
from pyweb import testing_eventual_assertions as m

def test_sync_callbacks_do_not_accept_awaitables():
    async def read():return 1
    for callback in (lambda:m.eventually(read),lambda:m.assert_eventually_not_equal(read,1),
                     lambda:m.poll_samples(read,1),lambda:m.eventually_all([read])):
        with pytest.raises(TypeError):callback()

def test_owned_timeout_cannot_be_suppressed():
    async def run():
        async def late():
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return "late"
        with pytest.raises(TimeoutError):
            await m.eventually_async(late,timeout=.01)
    asyncio.run(run())

def test_callback_timeout_is_not_previous_assertion():
    async def run():
        calls=0
        async def read():
            nonlocal calls
            calls+=1
            if calls==1:raise AssertionError("not ready")
            raise TimeoutError("transport")
        with pytest.raises(TimeoutError,match="transport"):
            await m.eventually_async(read,timeout=1,interval=.001)
    asyncio.run(run())

@pytest.mark.parametrize("name,value,args",[
    ("false",False,()),("less",1,(2,)),("between",2,(1,3)),
    ("not_equal",2,(1,)),("nonempty",[1],()),("empty",[],()),
    ("type",1,(int,)),("keys",{"a":1,"b":2},(["a"],)),
    ("exact_keys",{"a":1},(["a"],)),("subset",{"a":1,"b":2},({"a":1},)),
])
def test_async_assertions_retry_and_return(name,value,args):
    async def run():
        calls=0
        async def read():
            nonlocal calls
            calls+=1
            if calls==1:raise AssertionError("not ready")
            return value
        result=await getattr(m,"assert_eventually_"+name+"_async")(read,*args,timeout=.5,interval=.001)
        assert result==value
        assert calls==2
    asyncio.run(run())

def test_mapping_contract_rejects_extra_keys():
    async def run():
        async def read():return {"a":1,"b":2}
        with pytest.raises(AssertionError):
            await m.assert_eventually_exact_keys_async(read,["a"],timeout=.01,interval=.001)
        with pytest.raises(ValueError):
            await m.assert_eventually_between_async(read,2,1)
    asyncio.run(run())
