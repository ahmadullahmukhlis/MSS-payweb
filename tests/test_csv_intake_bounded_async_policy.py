from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.http_csv_intake import csv_intake_dependency

def test_async_policy():
    app=FastAPI()
    async def authorize(user,request):return request.headers.get("x-allow")=="yes"
    dep=csv_intake_dependency(lambda:"owner",authorize,["id"],parsers={"id":int})
    @app.post("/")
    def endpoint(rows=Depends(dep)):return rows
    client=TestClient(app)
    assert client.post("/",content=b"invalid").status_code==403
    response=client.post("/",content=b"id\n1\n",headers={"content-type":"text/csv","x-allow":"yes"})
    assert response.status_code==200
    assert response.json()==[{"id":1}]
