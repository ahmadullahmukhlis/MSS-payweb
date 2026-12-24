import asyncio
import pytest
from pyweb.health_async_registry import AsyncHealthChecks

async def yes():return True
async def no():return False

def test_atomic_registration_and_subset():
    async def run():
        checks=AsyncHealthChecks().register("one",yes)
        with pytest.raises(ValueError):
            checks.register_many({"two":{"callback":yes},"one":{"callback":no}})
        assert checks.names()==("one",)
        checks.register_many({"two":{"callback":no,"critical":False},"three":{"callback":yes}})
        assert checks.critical_names()==("one","three")
        assert checks.optional_names()==("two",)
        subset=checks.subset(["two","one"])
        assert checks.remove_many(["one","two"])==("one","two")
        assert subset.names()==("two","one")
        assert await subset.ready_subset(["one","two"])
        assert (await subset.summary())=={"ready":True,"total":2,"passed":1,"failed":("two",),"critical_failed":()}
    asyncio.run(run())

def test_authorized_snapshot_prevents_policy_mutation():
    async def run():
        checks=AsyncHealthChecks().register("one",yes).register("two",yes)
        def permit(actor,name):
            if name=="one":
                checks.remove("two")
                checks.register("two",no)
            return True
        assert all(v["ok"] for v in (await checks.run_authorized(["one","two"],actor=1,authorize=permit)).values())
        assert not (await checks.run_one("two"))["ok"]
    asyncio.run(run())

def test_denial_before_probe_and_selection():
    async def run():
        async def forbidden():pytest.fail("probe executed")
        checks=AsyncHealthChecks().register("one",forbidden).register("two",forbidden)
        with pytest.raises(PermissionError):
            await checks.run_authorized(["one","two"],actor=1,authorize=lambda a,n:n=="one")
        for names in ("one",[[]],["one","one"],["unknown"]):
            with pytest.raises(ValueError):await checks.run(names)
    asyncio.run(run())

def test_probe_and_global_deadline_cannot_be_suppressed():
    async def run():
        async def late():
            try:await asyncio.sleep(1)
            except asyncio.CancelledError:return True
        checks=AsyncHealthChecks().register("late",late,timeout=.001)
        assert not (await checks.run_one("late"))["ok"]
        checks=AsyncHealthChecks().register("late",late,timeout=1)
        assert not (await checks.run(deadline=.001))["late"]["ok"]
    asyncio.run(run())
