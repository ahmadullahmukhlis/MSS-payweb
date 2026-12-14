from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalToken,PersonalTokens
from pyweb.personal_token_routes import personal_token_router
def test_recent_auth_required_for_mutations(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"tokens.db"))
    for model in (User,PersonalToken):model.__table__.create(db.engine)
    with db.transaction() as s:s.add(User(id=1,email="a@example.test",password_hash="x"))
    service=PersonalTokens(db,["read"],lambda *a:True)
    def current(x_user:int=Header(0)):
        if x_user!=1:raise HTTPException(401)
        return {"id":x_user}
    def recent(x_user:int=Header(0),x_confirmed:str=Header("")):
        user=current(x_user)
        if x_confirmed!="yes":raise HTTPException(403)
        return user
    app=FastAPI();app.include_router(personal_token_router(service,current,recent))
    try:
        with TestClient(app) as c:
            path="/account/personal-tokens";data={"name":"CLI","abilities":["read"]};h={"X-User":"1"}
            assert c.post(path,headers=h,json=data).status_code==403
            h2={**h,"X-Confirmed":"yes"};r=c.post(path,headers=h2,json=data)
            assert r.status_code==201 and r.headers["cache-control"]=="no-store"
            issued=r.json();assert issued["token"].startswith("personal_")
            assert "token" not in c.get(path,headers=h).json()["data"][0]
            assert c.delete(path+"/"+issued["id"],headers=h).status_code==403
            assert c.delete(path+"/"+issued["id"],headers=h2).status_code==204
    finally:db.engine.dispose()
