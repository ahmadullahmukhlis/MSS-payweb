import asyncio
import pytest
from pyweb.event_subscription_patterns import async_subscription_dispatch_isolated,async_subscription_retry_failed

def test_delivery_and_retry():
    async def failing(payload):raise RuntimeError("failed")
    async def handler(payload):
        payload.append(2)
        return len(payload)
    async def run():
        registry={"orders.created":failing,"orders.*":handler}
        payload=[1]
        report=await async_subscription_dispatch_isolated(registry,"orders.created",payload,actor="owner",authorize=lambda *args:True)
        assert report[0]["ok"] is False and report[1]["result"]==2
        assert payload==[1]
        merged=await async_subscription_retry_failed({"orders.created":handler,"orders.*":handler},"orders.created",payload,report,actor="owner",authorize=lambda *args:True)
        assert all(r["ok"] for r in merged)
    asyncio.run(run())

def test_preflight():
    calls=[]
    async def authorize(actor,event,pattern):return pattern=="orders.created"
    with pytest.raises(PermissionError):
        asyncio.run(async_subscription_dispatch_isolated({"orders.created":calls.append,"orders.*":calls.append},"orders.created",1,actor="owner",authorize=authorize))
    assert not calls
