from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import PlainTextResponse
from pyweb.monitoring_asgi_response_byte_count import ResponseBytes
def test_bytes():
    records=[]
    app=FastAPI()
    app.add_middleware(ResponseBytes,record=records.append)
    @app.get("/")
    def index():return PlainTextResponse("abc")
    assert TestClient(app).get("/").text=="abc"
    assert records==[{"route":"/","bytes":3,"completed":True}]
