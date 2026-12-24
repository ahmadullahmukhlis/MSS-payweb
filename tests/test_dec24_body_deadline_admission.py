import asyncio
import pytest
from pyweb.http_body_deadline import (
    BodyIntakeTimeout, read_body_deadline, intake_admission, intake_routes,
    body_deadline_middleware, intake_policy,
)

SCOPE={"type":"http","method":"POST","path":"/upload","headers":[]}

@pytest.mark.parametrize("routes",[
    {"xx":{}},{("POST",):{}},{("POST","/upload"):None},
    {("POST","/upload"):{"unknown":1}},{("POST","//invalid"):{}},
    {("INVALID","/upload"):{}},
])
def test_route_config_errors(routes):
    with pytest.raises(ValueError):
        intake_routes(routes)

def test_receive_timeout_is_not_middleware_timeout():
    async def receive():
        raise TimeoutError("transport failure")
    with pytest.raises(TimeoutError,match="transport failure"):
        asyncio.run(intake_admission(SCOPE,receive,intake_policy(seconds=1)))

def test_intake_deadline_returns_408():
    async def receive():
        await asyncio.sleep(10)
    async def run():
        with pytest.raises(BodyIntakeTimeout):
            await read_body_deadline(SCOPE,receive,seconds=.001)
        body,response=await intake_admission(SCOPE,receive,intake_policy(seconds=.001))
        assert body is None and response.status_code==408
        assert response.headers["cache-control"]=="no-store"
    asyncio.run(run())

def test_snapshot_routes_do_not_follow_mutation():
    async def run():
        events=[]
        async def app(scope,receive,send):
            events.append((await receive())["body"])
        routes={("POST","/upload"):{"max_bytes":3}}
        wrapped=body_deadline_middleware(app,routes=routes)
        routes[("POST","/upload")]["max_bytes"]=1
        async def receive():
            return {"type":"http.request","body":b"abc"}
        await wrapped(SCOPE,receive,None)
        assert events==[b"abc"]
    asyncio.run(run())

def test_invalid_default_options():
    async def app(scope,receive,send):
        pass
    for value in ([],{"unknown":1}):
        with pytest.raises(ValueError):
            body_deadline_middleware(app,default=value)
