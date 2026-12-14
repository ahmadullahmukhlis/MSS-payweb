from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.monitoring_asgi_response_status_metrics import ResponseMetrics
def test_metrics():
    app=FastAPI()
    records=[]
    app.add_middleware(ResponseMetrics,record=records.append,clock=lambda:1)
    @app.get("/items/{id}")
    def item(id:int):return {"id":id}
    assert TestClient(app).get("/items/123").status_code==200
    assert records==[{"route":"/items/{id}","method":"GET","status":200,"completed":True,"seconds":0}]
