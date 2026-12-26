import asyncio
import pytest
from pyweb.events_async_subscriptions import AsyncSubscriptions,Subscription

P={"actor":"u","authorize":lambda *a:True}
def run(fn):asyncio.run(fn())
def test_priority():
    async def main():
        b=AsyncSubscriptions();seen=[]
        b.register("one","order.*",lambda e,p:seen.append("one")).register("two","order.created",lambda e,p:seen.append("two"),priority=10)
        await b.dispatch("order.created",**P)
        assert seen==["two","one"]
    run(main)
def test_wildcard_boundary():
    b=AsyncSubscriptions().register("a","order.*",lambda *a:None)
    assert b.matching("order.created")==("a",) and b.matching("orders.created")==() and b.matching("order")==()
def test_registration_atomic():
    b=AsyncSubscriptions(maximum=2)
    with pytest.raises(ValueError):b.register_many([Subscription("a","x",lambda *a:None),Subscription("a","y",lambda *a:None)])
    assert b.catalog()=={}
def test_capacity():
    b=AsyncSubscriptions(maximum=1).register("a","x",lambda *a:None)
    with pytest.raises(OverflowError):b.register("b","x",lambda *a:None)
def test_replace_and_remove():
    b=AsyncSubscriptions().register("a","x",lambda *a:1)
    b.replace("a","y",lambda *a:2)
    assert b.matching("x")==() and b.clear_pattern("y")==("a",)
    assert not b.unregister("a")
def test_policy_before_effects():
    async def main():
        b=AsyncSubscriptions().register("a","x",lambda *a:pytest.fail("early delivery")).register("b","x",lambda *a:None)
        with pytest.raises(PermissionError):await b.dispatch("x",actor="u",authorize=lambda a,e,n,p:n=="a")
    run(main)
def test_once_concurrent():
    async def main():
        b=AsyncSubscriptions();calls=[]
        async def once(*a):calls.append(1);await asyncio.sleep(.01)
        b.register("a","x",once,once=True)
        await asyncio.gather(b.dispatch("x",**P),b.dispatch("x",**P))
        assert calls==[1] and b.catalog()=={}
    run(main)
def test_payload_isolated():
    async def main():
        b=AsyncSubscriptions().register("a","x",lambda e,p:p.append(2)).register("b","x",lambda e,p:p)
        payload=[1]
        r=await b.dispatch("x",payload,**P)
        assert r["b"]["value"]==[1] and payload==[1]
    run(main)
def test_settled():
    async def main():
        def fail(*a):raise ValueError("private")
        b=AsyncSubscriptions().register("a","x",fail).register("b","x",lambda *a:2)
        r=await b.dispatch("x",settled=True,**P)
        assert r=={"a":{"status":"failed","error_type":"ValueError"},"b":{"status":"ok","value":2}}
    run(main)
def test_timeout():
    async def main():
        async def slow(*a):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return 1
        b=AsyncSubscriptions().register("a","x",slow)
        with pytest.raises(TimeoutError):await b.dispatch("x",timeout=.01,**P)
        with pytest.raises(LookupError):await b.dispatch("y",required=True,**P)
    run(main)
