import pytest
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request
from pyweb.http_csv_intake import *

def req(headers):return Request({"type":"http","headers":headers,"method":"POST","path":"/import"})
def test_policy():
    assert csv_intake_policy(["id"])["header"]==("id",)
def test_error():
    assert csv_intake_error(422).status_code==422
def test_type():
    with pytest.raises(HTTPException):csv_intake_content_type(req([(b"content-type",b"application/json")]))
def test_length():
    assert csv_intake_length(req([(b"content-length",b"4")]),10)==4
def test_read():
    chunks=[{"type":"http.request","body":b"id\n1\n","more_body":False}]
    async def receive():return chunks.pop(0)
    r=Request({"type":"http","headers":[(b"content-type",b"text/csv")],"method":"POST","path":"/import"},receive)
    assert asyncio.run(csv_intake_read(r,maximum=10,seconds=1))==b"id\n1\n"
def test_parse():
    assert csv_intake_parse(b"id\n1\n",csv_intake_policy(["id"],parsers={"id":int}))==[{"id":1}]
def test_unique():
    with pytest.raises(HTTPException):csv_intake_unique([{"id":1},{"id":1}],["id"])
def test_denied():
    async def check():await csv_intake_resolve(req([]),None,csv_intake_policy(["id"]),lambda *a:True)
    with pytest.raises(HTTPException) as e:asyncio.run(check())
    assert e.value.status_code==403
def test_dependency():
    assert callable(csv_intake_dependency(lambda:"u",lambda *a:True,["id"]))
def test_router():
    app=FastAPI()
    app.include_router(csv_intake_router(lambda:"u",lambda *a:True,["id"],lambda rows:{"count":len(rows)},unique=["id"]))
    client=TestClient(app)
    assert client.post("/import",content="id\n1\n",headers={"Content-Type":"text/csv"}).json()=={"count":1}
    assert client.post("/import",content="id\n1\n1\n",headers={"Content-Type":"text/csv"}).status_code==422
