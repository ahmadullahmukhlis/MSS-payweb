import asyncio
from pyweb.health_async_registry import AsyncHealthChecks
def test_probes():
    async def good():return True
    async def slow():await asyncio.sleep(1)
    async def run():
        checks=AsyncHealthChecks().register("good",good).register("slow",slow,timeout=.001)
        assert not await checks.ready()
        assert (await checks.response()).status_code==503
        checks.remove("slow")
        assert await checks.ready()
    asyncio.run(run())
