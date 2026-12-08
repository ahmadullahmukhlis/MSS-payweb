from contextlib import asynccontextmanager
from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.core_provider_lifespan_resources import managed_lifespan
def test_lifespan():
    calls=[]
    @asynccontextmanager
    async def resource(app):
        calls.append("start")
        app.container.instance("resource",42)
        try:yield
        finally:calls.append("stop")
    app=Application(lifespan=managed_lifespan(resource))
    with TestClient(app):
        assert app.container.resolve("resource")==42
    assert calls==["start","stop"]
