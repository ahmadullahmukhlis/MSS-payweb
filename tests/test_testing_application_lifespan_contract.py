import asyncio
from contextlib import asynccontextmanager
from pyweb.core import Application
from pyweb.testing_application_lifespan_contract import test_lifespan
def test_lifecycle():
    events=[]
    @asynccontextmanager
    async def lifespan(app):
        events.append("start")
        try:yield {"ready":True}
        finally:events.append("stop")
    app=Application(lifespan=lifespan)
    async def run():
        async with test_lifespan(app) as state:
            assert state=={"ready":True}
            assert events==["start"]
    asyncio.run(run())
    assert events==["start","stop"]
