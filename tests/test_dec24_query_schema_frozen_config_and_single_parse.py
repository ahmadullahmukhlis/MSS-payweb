import asyncio
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import security_request_query_budget as m

def test_dependency_snapshots_schema_and_parses_once(monkeypatch):
    allowed=["id","tag"]
    required=["id"]
    repeatable=["tag"]
    dependency=m.query_schema_dependency(allowed,required=required,repeatable=repeatable)
    allowed.append("secret")
    required.clear()
    repeatable.clear()
    app=FastAPI()
    @app.get("/")
    def route(values=Depends(dependency)):return values
    original=m.parse_query
    calls=[]
    def parse(*a,**k):
        calls.append(True)
        return original(*a,**k)
    monkeypatch.setattr(m,"parse_query",parse)
    with TestClient(app) as c:
        assert c.get("/?id=1&tag=a&tag=b").json()=={"id":"1","tag":["a","b"]}
        assert calls==[True]
        for query in ("?tag=a","?id=1&secret=x","?id=1&id=2","?id=%FF"):
            r=c.get("/"+query)
            assert r.status_code==400
            assert r.headers["cache-control"]=="no-store"

def test_middleware_snapshot_and_status():
    async def run():
        allowed=["id"]
        required=["id"]
        async def app(scope,receive,send):
            await send({"type":"http.response.start","status":200,"headers":[]})
        middleware=m.query_schema_middleware(app,allowed,required=required,
            max_bytes=20,max_key_bytes=10,max_value_bytes=10)
        allowed.append("extra")
        required.clear()
        for query,status in [(b"id=1",200),(b"",400),(b"id=1&extra=2",400),(b"id="+b"x"*20,414)]:
            output=[]
            async def send(message):output.append(message)
            await middleware({"type":"http","query_string":query},None,send)
            assert output[0]["status"]==status
    asyncio.run(run())

@pytest.mark.parametrize("options",[{"max_fields":False},{"max_bytes":0},{"unknown":1}])
def test_invalid_configuration_rejected_at_construction(options):
    for factory in (lambda:m.query_schema_dependency(["id"],**options),
                    lambda:m.query_schema_middleware(None,["id"],**options),
                    lambda:m.query_schema_factory(["id"],**options)):
        with pytest.raises(ValueError):factory()
