from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_request_timing_middleware import RequestTiming

def test_timing():
    records=[]
    app=FastAPI()
    app.add_middleware(RequestTiming,observe=records.append)
    @app.get("/items/{id}")
    def item(id:int):return {"id":id}
    assert TestClient(app).get("/items/42").status_code==200
    assert records[0]["route"]=="/items/{id}"
    assert records[0]["completed"] is True
    assert records[0]["status"]==200
