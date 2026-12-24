import asyncio
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import security_async_policy_composition as m

async def yes(*args):return True
async def no(*args):return False
async def error(*args):raise RuntimeError("policy error")

def test_all_any_and_threshold():
    async def run():
        assert await m.async_all_policies(yes,lambda:True)()
        assert not await m.async_all_policies(no,error)()
        assert await m.async_any_policy(no,yes)()
        assert not await m.async_any_policy(error,yes)()
        with pytest.raises(RuntimeError):await m.async_any_policy(error,yes,fail_closed=False)()
        assert await m.async_threshold_policy(2,yes,no,yes)()
        assert not await m.async_threshold_policy(2,no,no,error)()
        assert not await m.async_all_policies(lambda:1)()
    asyncio.run(run())

def test_denial_precedes_grant():
    async def run():
        def forbidden():pytest.fail("grant executed")
        assert not await m.async_denial_overrides(forbidden,yes)()
        assert not await m.async_denial_overrides(forbidden,error)()
        assert await m.async_denial_overrides(yes,no)()
        assert not await m.async_conditional_policy(no,error)()
    asyncio.run(run())

def test_reports_and_selection_snapshot():
    async def run():
        policies={"yes":yes,"no":no,"error":error}
        assert await m.async_evaluate_policies(policies)=={"yes":True,"no":False,"error":False}
        async def selector():
            policies["yes"]=no
            return "yes"
        check=m.async_policy_map(policies,selector)
        assert await check()
        with pytest.raises(PermissionError):await m.async_require_policy(no)
        assert await m.async_require_policy(yes)
    asyncio.run(run())

def test_owned_deadline_and_external_cancellation():
    async def run():
        async def suppress():
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return True
        assert not await m.async_policy_timeout(suppress,seconds=.001)()
        started=asyncio.Event()
        async def wait():
            started.set()
            await asyncio.sleep(10)
        task=asyncio.create_task(m.async_policy_timeout(wait)())
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
    asyncio.run(run())

def test_dependency_denies_without_cache():
    app=FastAPI()
    @app.get("/denied",dependencies=[Depends(m.async_policy_dependency(no))])
    def denied():pytest.fail("endpoint executed")
    @app.get("/allowed",dependencies=[Depends(m.async_policy_dependency(yes))])
    def allowed():return {"ok":True}
    with TestClient(app) as client:
        response=client.get("/denied")
        assert response.status_code==403
        assert response.headers["cache-control"]=="no-store"
        assert client.get("/allowed").json()=={"ok":True}
