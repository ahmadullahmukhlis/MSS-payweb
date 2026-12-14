from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.reactive_rendered_html_limit import BoundedComponents
def test_budget():
    c=BoundedComponents(lambda u,n:True,max_html_bytes=4)
    c.register("Demo","{{ value }}",lambda u:{"value":"long text"},{})
    app=FastAPI()
    app.include_router(c.router(lambda:1))
    assert TestClient(app).get("/components/Demo").status_code==500
