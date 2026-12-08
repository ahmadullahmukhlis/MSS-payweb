from fastapi import FastAPI
from pyweb.security_route_method_audit import unexpected_methods
def test_methods():
    app=FastAPI()
    @app.post("/items")
    def create():return {}
    @app.delete("/items")
    def remove():return {}
    assert unexpected_methods(app,approved={"/items":["POST"]})==[("/items","DELETE")]
