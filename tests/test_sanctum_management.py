import secrets,time
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.security import digest
from pyweb.sanctum import ScopedToken,ScopedTokens
from pyweb.sanctum_routes import token_router

def test_owner_inventory_never_returns_secrets(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"tokens.db"))
    for model in (User,Token,ScopedToken):model.__table__.create(db.engine)
    auth=Auth(db)
    raw=secrets.token_urlsafe(32)
    with db.transaction() as s:
        owner=User.create(s,email="owner@example.org",password_hash="x").id
        s.add(Token(digest=digest(raw),user_id=owner,expires=int(time.time())+3600))
    service=ScopedTokens(db,["read","write"])
    app=FastAPI()
    app.include_router(token_router(auth,service,lambda u,a,abilities:"write" not in abilities))
    try:
        with TestClient(app) as c:
            headers={"Authorization":"Bearer "+raw}
            path="/account/tokens"
            assert c.post(path,headers=headers,json={"abilities":["write"]}).status_code==403
            response=c.post(path,headers=headers,json={"abilities":["read"]})
            assert response.status_code==201
            issued=response.json()
            result=c.get(path,headers=headers).json()["data"]
            assert len(result)==1 and set(result[0])=={"id","abilities","expires"}
            assert result[0]["id"]==issued["id"]
            assert service.listing(owner+1)["data"]==[]
            assert c.delete(path+"/"+issued["id"],headers=headers).status_code==204
            assert c.get(path,headers=headers).json()["data"]==[]
        service.issue(owner,raw,["read"])
        with db.transaction() as s:s.get(Token,digest(raw)).expires=0
        assert service.prune()==1
    finally:db.engine.dispose()
