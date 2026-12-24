import asyncio
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from pyweb.http_json_body_strict import read_json_bytes

def request(receive):
    return Request({"type":"http","method":"POST","headers":[(b"content-type",b"application/json")]},receive)

def test_transport_timeout_not_owned():
    async def run():
        async def receive():raise TimeoutError("transport")
        with pytest.raises(TimeoutError,match="transport"):
            await read_json_bytes(request(receive),timeout=1)
    asyncio.run(run())

def test_deadline_and_suppressed_cancellation():
    async def run(suppress):
        async def receive():
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:
                if not suppress:raise
                return {"type":"http.request","body":b"{}","more_body":False}
        with pytest.raises(HTTPException) as exc:
            await read_json_bytes(request(receive),timeout=0.001)
        assert exc.value.status_code==408
        assert exc.value.headers["Cache-Control"]=="no-store"
    asyncio.run(run(False))
    asyncio.run(run(True))

def test_external_cancellation_propagates():
    async def run():
        started=asyncio.Event()
        async def receive():
            started.set()
            await asyncio.sleep(10)
        task=asyncio.create_task(read_json_bytes(request(receive),timeout=1))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
    asyncio.run(run())

def test_valid_request_unchanged():
    async def run():
        async def receive():return {"type":"http.request","body":b"{}","more_body":False}
        assert await read_json_bytes(request(receive))==b"{}"
    asyncio.run(run())
