import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.health_async_registry import AsyncHealthChecks


def test_deadline_marks_unstarted_and_running_probes_failed():
    async def run():
        checks=AsyncHealthChecks(concurrency=1)
        closed=[]
        async def blocked():
            try:await asyncio.sleep(10)
            finally:closed.append(True)
        async def other():
            pytest.fail("Should not start")
        checks.register("first",blocked).register("second",other,critical=False)
        report=await checks.run(deadline=.02)
        assert report=={"first":{"ok":False,"critical":True},"second":{"ok":False,"critical":False}}
        assert closed==[True]
    asyncio.run(run())


def test_registry_snapshot_during_probe():
    async def run():
        checks=AsyncHealthChecks(concurrency=1)
        async def first():
            checks.remove("second")
            return True
        async def second():
            return True
        checks.register("first",first).register("second",second)
        assert all(row["ok"] for row in (await checks.run()).values())
        assert "second" not in checks.catalog()
    asyncio.run(run())


def test_cancel_cleans_tasks():
    async def run():
        checks=AsyncHealthChecks()
        started=asyncio.Event()
        closed=[]
        async def blocked():
            started.set()
            try:await asyncio.sleep(10)
            finally:closed.append(True)
        checks.register("first",blocked)
        task=asyncio.create_task(checks.run())
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert closed==[True]
    asyncio.run(run())


def test_public_readiness_deadline():
    checks=AsyncHealthChecks()
    async def blocked():
        await asyncio.sleep(10)
    checks.register("private_name",blocked)
    app=FastAPI()
    app.include_router(checks.router(deadline=.01))
    response=TestClient(app).get("/health/ready")
    assert response.status_code==503
    assert response.json()=={"status":"unavailable"}
    assert response.headers["cache-control"]=="no-store"
