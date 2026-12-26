import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_dec26y_cached_health_lifecycle import setup

def run(fn):asyncio.run(fn())

def test_initial_review():
    async def main():
        s,c,calls=setup()
        assert await s.review()=={"revision":0,"generation":0,"fresh":False,"remaining":0}
        assert await s.peek() is None and not calls
    run(main)

def test_peek_isolation():
    async def main():
        s,c,calls=setup();await s.report()
        row=await s.peek();row["report"]["checks"]["db"]["ok"]=False
        assert (await s.peek())["report"]["ready"] and (await s.peek())["report"]["checks"]["db"]["ok"]
        assert len(calls)==1
    run(main)

def test_peek_expired():
    async def main():
        s,c,calls=setup();await s.report();c[0]+=6
        assert await s.peek() is None and not (await s.review())["fresh"] and len(calls)==1
    run(main)

def test_conditional_refresh():
    async def main():
        s,c,calls=setup()
        result=await s.refresh_reviewed(0)
        assert result=={"applied":True,"revision":1,"generation":1,"ready":True}
        assert await s.refresh_reviewed(0)=={"applied":False,"revision":1}
        assert len(calls)==1
    run(main)

def test_concurrent_review():
    async def main():
        s,c,calls=setup()
        rows=await asyncio.gather(*(s.refresh_reviewed(0) for _ in range(8)))
        assert sum(r["applied"] for r in rows)==1 and len(calls)==1
    run(main)

def test_invalidation_review():
    async def main():
        s,c,calls=setup();await s.report()
        assert await s.invalidate_reviewed(0)=={"applied":False,"revision":1}
        assert await s.invalidate_reviewed(1)=={"applied":True,"revision":2}
        assert await s.peek() is None
        assert (await s.review())["generation"]==1
    run(main)

def test_normal_invalidation_changes_revision():
    async def main():
        s,c,calls=setup();await s.report();await s.invalidate()
        assert (await s.review())["revision"]==2
        assert not (await s.refresh_reviewed(1))["applied"]
    run(main)

def test_refresh_failure_changes_revision():
    async def main():
        s,c,calls=setup()
        async def error(**kw):raise RuntimeError("private")
        s._checks.run=error
        with pytest.raises(RuntimeError):await s.refresh_reviewed(0)
        assert (await s.review())["revision"]==1 and await s.peek() is None
        assert not (await s.refresh_reviewed(0))["applied"]
    run(main)

def test_http_conflicts():
    s,c,calls=setup();app=FastAPI()
    app.include_router(s.router(current_user=lambda:"u",authorize=lambda a:True,authorize_admin=lambda *a:True))
    with TestClient(app) as client:
        rev=client.get("/health/cache-review").json()["revision"]
        assert client.post("/health/refresh-reviewed",params={"revision":rev}).status_code==200
        assert client.post("/health/refresh-reviewed",params={"revision":rev}).status_code==409
        assert client.post("/health/invalidate-reviewed",params={"revision":rev}).status_code==409
        assert len(calls)==1

def test_http_policy():
    s,c,calls=setup();app=FastAPI()
    app.include_router(s.router(current_user=lambda:"u",authorize=lambda a:True,authorize_admin=lambda a,op:op=="status"))
    with TestClient(app) as client:
        assert client.get("/health/cache-review").status_code==200
        assert client.post("/health/refresh-reviewed",params={"revision":0}).status_code==403
        assert client.post("/health/invalidate-reviewed",params={"revision":0}).status_code==403
        assert not calls
