import asyncio
from pyweb.core import Application
from pyweb.testing_asgi_request_concurrency import concurrent_requests
def test_scopes():
    app=Application()
    app.container.bind("request",lambda c:[],scoped=True)
    @app.get("/{value}")
    async def route(value:int):
        state=app.container.resolve("request")
        state.append(value)
        await asyncio.sleep(0)
        return state
    responses=asyncio.run(concurrent_requests(app,["/1","/2","/3"]))
    assert [r.json() for r in responses]==[[1],[2],[3]]
