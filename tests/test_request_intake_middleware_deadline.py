import asyncio
import pytest
from pyweb.http_request_size_limit import RequestSizeLimit,StrictRequestSizeLimit,request_policy_middleware

def invoke(factory,receive,headers=(),scope_type="http",**options):
    async def run():
        messages=[]
        async def send(message):messages.append(message)
        async def app(scope,receive,send):
            if scope["type"]!="http":return
            body=await receive()
            await send({"type":"http.response.start","status":200,"headers":[]})
            await send({"type":"http.response.body","body":body["body"]})
        await factory(app,**options)({"type":scope_type,"method":"POST","path":"/",
            "headers":headers},receive,send)
        return messages
    return asyncio.run(run())

@pytest.mark.parametrize("factory",[RequestSizeLimit,StrictRequestSizeLimit])
def test_conflicting_framing_rejected_before_read(factory):
    async def receive():pytest.fail("Must not read")
    result=invoke(factory,receive,[(b"content-length",b"1"),(b"transfer-encoding",b"chunked")])
    assert result[0]["status"]==400
    assert (b"cache-control",b"no-store") in result[0]["headers"]

@pytest.mark.parametrize("factory",[RequestSizeLimit,StrictRequestSizeLimit])
def test_deadline_and_invalid_messages(factory):
    async def slow():
        await asyncio.sleep(1)
        return {"type":"http.request","body":b""}
    assert invoke(factory,slow,timeout=.01)[0]["status"]==408
    async def malformed():return {"type":"http.request","body":b"x","more_body":1}
    assert invoke(factory,malformed)[0]["status"]==400
    async def disconnected():return {"type":"http.disconnect"}
    assert invoke(factory,disconnected)==[]

def test_route_policy_timeout():
    async def slow():await asyncio.sleep(1)
    result=invoke(request_policy_middleware,slow,routes={},
        default={"max_bytes":128,"max_messages":8},timeout=.01)
    assert result[0]["status"]==408

@pytest.mark.parametrize("value",[True,0,float("inf"),301])
def test_invalid_timeout(value):
    with pytest.raises(ValueError):RequestSizeLimit(lambda:None,timeout=value)

def test_non_http_passes_through():
    async def receive():pytest.fail("Unexpected read")
    assert invoke(RequestSizeLimit,receive,scope_type="websocket")==[]
