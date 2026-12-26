import asyncio
import httpx
import pytest
from pyweb.http_retry_policy import RetryPolicy
from pyweb.http_client_async import AsyncServiceHttp

def run(events,*,method="GET",policy=None,**options):
    calls=[];waits=[]
    async def main():
        async def send():
            item=events[len(calls)];calls.append(item)
            if isinstance(item,BaseException):raise item
            return item
        async def wait(delay):waits.append(delay)
        return await (policy or RetryPolicy()).execute_async(method,send,wait=wait,**options)
    return asyncio.run(main()),calls,waits

def response(status=200,**kwargs):return httpx.Response(status,**kwargs)

def test_opt_in():
    result,calls,waits=run([httpx.ConnectError("offline"),response()],transport_errors=True)
    assert result.status_code==200 and len(calls)==2 and waits==[.25]

def test_default_off():
    with pytest.raises(httpx.ConnectError):run([httpx.ConnectError("offline"),response()])

def test_read_timeout():
    result,calls,_=run([httpx.ReadTimeout("slow"),response()],transport_errors=True)
    assert len(calls)==2 and result.status_code==200

def test_unconfigured_method():
    with pytest.raises(httpx.ConnectError):run([httpx.ConnectError("offline"),response()],method="POST",transport_errors=True)

def test_nontransient():
    with pytest.raises(httpx.UnsupportedProtocol):run([httpx.UnsupportedProtocol("bad")],transport_errors=True)

def test_wait_budget():
    with pytest.raises(httpx.ConnectError):run([httpx.ConnectError("offline")],transport_errors=True,max_wait=0)

def test_jitter():
    result,calls,waits=run([httpx.ConnectError("offline"),response(503),response()],transport_errors=True,jitter=lambda:.5)
    assert result.status_code==200 and len(calls)==3 and waits==[.125,.25]

def test_invalid_jitter():
    with pytest.raises(ValueError):run([response(503)],jitter=lambda:2)

def test_retry_after_not_shortened():
    policy=RetryPolicy(respect_retry_after=True)
    result,calls,waits=run([response(429,headers={"Retry-After":"4"}),response()],policy=policy,jitter=lambda:0)
    assert waits==[4] and result.status_code==200

def test_adapter_idempotency():
    async def main():
        calls=[]
        async def handler(req):
            calls.append((req.headers.get("Idempotency-Key"),req.content))
            if len(calls)==1:raise httpx.ReadTimeout("slow")
            return response()
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            service=AsyncServiceHttp("https://example.test",client=client)
            policy=RetryPolicy(methods={"POST"},delay=0)
            with pytest.raises(ValueError):
                await service.retry_request("POST","/jobs",policy=policy,json={"x":1},transport_errors=True)
            assert not calls
            result=await service.retry_request("POST","/jobs",policy=policy,json={"x":1},idempotency_key="job-1",transport_errors=True)
            assert result.status_code==200 and calls==[("job-1",b'{"x":1}')]*2
    asyncio.run(main())
