from fastapi import HTTPException
from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.reactive import Components
from pyweb.reactive_component_router_provider import ReactiveProvider
def test_provider():
    components=Components(lambda u,n:True)
    components.register("Greeting","Hello {{ name }}",lambda u:{"name":u["name"]},{})
    def user():return {"name":"Ada"}
    app=Application(providers=[ReactiveProvider(components,user)])
    assert app.container.resolve(Components) is components
    assert TestClient(app).get("/components/Greeting").json()=={"html":"Hello Ada"}
