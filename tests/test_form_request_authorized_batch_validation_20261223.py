
import pytest
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from pyweb.form_request import FormRequest
from pyweb.validation import ValidationError

def test_batch_and_projection():
    f=FormRequest({"name":"required|string"},authorize=lambda user,request:user==1)
    rows=[{"name":"a"},{"name":"b"}]
    assert f.validate_batch(rows)==tuple(rows)
    assert f.batch_results([rows[0],{}])[0]["valid"]
    assert set(f.batch_errors([rows[0],{}]))=={1}
    assert f.authorized_batch(1,None,rows)==tuple(rows)
    with pytest.raises(HTTPException):
        f.authorized_batch(0,None,rows)
    assert f.validate_required(rows[0],"name")==rows[0]
    with pytest.raises(ValidationError):
        f.validate_required(rows[0],"missing")
    assert f.validate_transform(rows[0],{"name":str.upper})=={"name":"A"}
    rules={"name":lambda row:None if row["name"]=="a" else "Invalid"}
    assert f.validate_cross(rows[0],rules)==rows[0]
    assert f.authorized_cross(1,None,rows[0],rules)==rows[0]
    with pytest.raises(ValidationError):
        f.authorized_cross(1,None,rows[1],rules)

def test_http_dependencies():
    from fastapi import Depends, Request
    f=FormRequest({"name":"required|string"},authorize=lambda user,request:user==1)
    app=FastAPI()
    @app.post("/required")
    def required(data=Depends(f.dependency_required(lambda:1,"name"))):
        return data
    @app.post("/cross")
    async def cross(request:Request):
        return await f.resolve_cross(1,request,{"name":lambda row:"Invalid" if row["name"]=="bad" else None})
    with TestClient(app) as client:
        assert client.post("/required",json={"name":"a"}).json()=={"name":"a"}
        assert client.post("/cross",json={"name":"bad"}).status_code==422
        assert client.post("/cross",json={"name":"a"}).status_code==200
