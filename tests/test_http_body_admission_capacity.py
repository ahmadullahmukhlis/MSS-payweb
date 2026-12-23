import asyncio
import pytest
from pyweb.http_body_admission_capacity import BodyAdmissionCapacity


def scope(path="/upload",method="POST",headers=()):
    return {"type":"http","path":path,"method":method,"headers":list(headers)}


def gate(app,**options):
    return BodyAdmissionCapacity(app,routes={("POST","/upload"):{"max_bytes":4,"seconds":.05}},
        **{"max_active":2,"max_reserved_bytes":8,**options})


async def exchange(middleware,request=None,events=None):
    messages=[]
    events=iter(events if events is not None else [{"type":"http.request","body":b"ok","more_body":False}])
    async def receive():
        return next(events)
    async def send(message):
        messages.append(message)
    await middleware(request or scope(),receive,send)
    return messages


async def app(scope,receive,send):
    message=await receive()
    await send({"type":"http.response.start","status":200,"headers":[]})
    await send({"type":"http.response.body","body":message["body"]})


def test_body_replayed():
    async def run():
        m=gate(app)
        result=await exchange(m)
        assert result[1]["body"]==b"ok"
        assert m.statistics()["reserved_bytes"]==0
    asyncio.run(run())


def test_opt_in_route():
    assert asyncio.run(exchange(gate(app),scope("/other")))[0]["status"]==200


def test_invalid_length():
    result=asyncio.run(exchange(gate(app),scope(headers=[(b"content-length",b"3")])))
    assert result[0]["status"]==400


def test_body_limit():
    result=asyncio.run(exchange(gate(app),events=[{"type":"http.request","body":b"12345","more_body":False}]))
    assert result[0]["status"]==413


def test_capacity_and_no_read():
    async def run():
        release=asyncio.Event()
        started=asyncio.Event()
        async def slow(scope,receive,send):
            started.set()
            await release.wait()
            await app(scope,receive,send)
        m=gate(slow,max_active=1)
        task=asyncio.create_task(exchange(m))
        await started.wait()
        result=await exchange(m,events=[])
        assert result[0]["status"]==503
        assert (b"retry-after",b"1") in result[0]["headers"]
        assert m.statistics()["rejected"]==1
        release.set()
        await task
        assert m.statistics()["active"]==0
    asyncio.run(run())


def test_aggregate_bytes():
    async def run():
        release=asyncio.Event()
        started=asyncio.Event()
        async def slow(scope,receive,send):
            started.set()
            await release.wait()
            await app(scope,receive,send)
        m=gate(slow,max_reserved_bytes=4)
        task=asyncio.create_task(exchange(m))
        await started.wait()
        assert (await exchange(m,events=[]))[0]["status"]==503
        release.set()
        await task
    asyncio.run(run())


def test_deadline_releases_reservation():
    async def run():
        m=gate(app)
        messages=[]
        async def receive():
            await asyncio.sleep(1)
        async def send(message):
            messages.append(message)
        await m(scope(),receive,send)
        assert messages[0]["status"]==408
        assert m.statistics()["active"]==0
    asyncio.run(run())


def test_disconnect_releases_capacity():
    async def run():
        m=gate(app)
        assert await exchange(m,events=[{"type":"http.disconnect"}])==[]
        assert m.statistics()["active"]==0
    asyncio.run(run())


def test_application_failure_releases_capacity():
    async def run():
        async def failing(*args):
            raise RuntimeError("failed")
        m=gate(failing)
        with pytest.raises(RuntimeError):
            await exchange(m)
        assert m.statistics()["reserved_bytes"]==0
    asyncio.run(run())


def test_configuration_validation():
    with pytest.raises(ValueError):
        gate(app,max_reserved_bytes=3)
    with pytest.raises(ValueError):
        gate(app,max_active=True)
    with pytest.raises(ValueError):
        gate(app,retry_after=0)
