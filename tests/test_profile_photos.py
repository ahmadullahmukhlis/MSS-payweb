from io import BytesIO
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth, User, Token
from pyweb.accounts import AccountState
from pyweb.security import BrowserSession
from pyweb.profile_photos import ProfilePhoto, install_profile_photos, normalize_photo

Image=pytest.importorskip("PIL.Image")

def sample():
    output=BytesIO()
    Image.new("RGB",(500,300),"blue").save(output,format="PNG")
    return output.getvalue()

def test_normalization():
    with Image.open(BytesIO(normalize_photo(sample()))) as result:
        assert result.size==(256,256)
        assert result.format=="PNG"
    with pytest.raises(ValueError):normalize_photo(b"not an image")

def test_private_photo_lifecycle():
    db=Database("sqlite://")
    for model in (User,Token,AccountState,BrowserSession,ProfilePhoto):
        model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False)
    app=FastAPI()
    app.include_router(auth.router)
    assert install_profile_photos(app,auth)
    assert not install_profile_photos(app,auth)
    client=TestClient(app)
    def register(email):
        result=client.post("/auth/register",json={"email":email,"password":"original-password-123"})
        assert result.status_code==201
        return {"Authorization":"Bearer "+result.json()["access_token"]}
    first=register("first@example.org")
    second=register("second@example.org")
    path="/api/account/photo"
    assert client.get(path).status_code==401
    assert client.get(path,headers=first).status_code==404
    assert client.put(path,headers={**first,"Content-Type":"image/png"},content=b"bad").status_code==422
    assert client.put(path,headers={**first,"Content-Type":"image/png"},content=sample()).status_code==200
    response=client.get(path,headers=first)
    assert response.status_code==200
    assert response.headers["content-type"]=="image/png"
    assert "no-store" in response.headers["cache-control"]
    assert client.get(path,headers=second).status_code==404
    assert client.delete(path,headers=second).status_code==204
    assert client.get(path,headers=first).status_code==200
    assert client.delete(path,headers=first).status_code==204
    assert not client.get(path+"/status",headers=first).json()["present"]
    db.engine.dispose()
