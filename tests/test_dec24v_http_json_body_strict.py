import asyncio
from itertools import repeat
import pytest
from fastapi import FastAPI,Depends,Request,HTTPException
from fastapi.testclient import TestClient
from pyweb.http_json_body_strict import strict_json,strict_json_dependency,read_json_bytes

def test_multiple_dependencies_and_request_body():
    app=FastAPI()
    @app.post("/")
    async def endpoint(request:Request,a=Depends(strict_json_dependency(required=["a"])),
                       b=Depends(strict_json_dependency(required=["b"]))):
        return {"same":a==b,"body":(await request.body()).decode()}
    r=TestClient(app).post("/",content=b'{"a":1,"b":2}',headers={"content-type":"application/json"})
    assert r.status_code==200 and r.json()=={"same":True,"body":'{"a":1,"b":2}'}

def request(receive):
    return Request({"type":"http","method":"POST","path":"/","headers":[(b"content-type",b"application/json")]},receive)

def test_reused_body_preserves_stricter_budgets():
    async def run():
        rows=iter([{"type":"http.request","body":b'{"a":',"more_body":True},
                   {"type":"http.request","body":b"1}","more_body":False}])
        async def receive():return next(rows)
        r=request(receive)
        assert await strict_json(r)=={"a":1}
        assert await r.body()==b'{"a":1}'
        for options in ({"max_messages":1},{"max_bytes":6}):
            with pytest.raises(HTTPException) as err:await strict_json(r,**options)
            assert err.value.status_code==413
    asyncio.run(run())

def test_receive_timeout_not_misclassified_and_failed_stream_not_reused():
    async def run():
        async def receive():raise TimeoutError("transport")
        r=request(receive)
        with pytest.raises(TimeoutError,match="transport"):await read_json_bytes(r)
        with pytest.raises(HTTPException) as exc:await read_json_bytes(r)
        assert exc.value.status_code==400
        async def slow():await asyncio.sleep(1)
        with pytest.raises(HTTPException) as exc:await read_json_bytes(request(slow),timeout=.001)
        assert exc.value.status_code==408
    asyncio.run(run())

def test_policy_inventory_rejected_without_consuming_unbounded_iterable():
    for required in (repeat("a"),"a",["a"]*1001,[[]]):
        with pytest.raises(ValueError):strict_json_dependency(required=required)
