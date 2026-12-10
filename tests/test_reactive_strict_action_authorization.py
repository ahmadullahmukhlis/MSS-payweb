from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.reactive_strict_action_authorization import StrictComponents
def test_strict():
    components=StrictComponents(lambda u,n:1,authorize_action=lambda u,n,a:True)
    components.register("Demo","hello",lambda u:{},{})
    app=FastAPI()
    app.include_router(components.router(lambda:1))
    assert TestClient(app).get("/components/Demo").status_code==403
