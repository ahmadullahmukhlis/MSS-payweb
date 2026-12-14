from types import SimpleNamespace
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.social import SocialIdentity
from pyweb.social_identity_inventory import identity_router
def test_inventory_excludes_subjects_and_other_owners(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"identities.db"))
    User.__table__.create(db.engine);SocialIdentity.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=1,email="a@example.test",password_hash="x"),User(id=2,email="b@example.test",password_hash="x")]);s.flush()
            s.add_all([SocialIdentity(provider="google",subject="secret",user_id=1),SocialIdentity(provider="github",subject="foreign",user_id=2)])
        def current(x_user:int=Header(0)):
            if not x_user:raise HTTPException(401)
            return {"id":x_user}
        app=FastAPI();app.include_router(identity_router(SimpleNamespace(db=db,current_user=current)))
        with TestClient(app) as c:
            assert c.get("/account/social/providers").status_code==401
            response=c.get("/account/social/providers",headers={"x-user":"1"})
            assert response.json()=={"providers":["google"]}
            assert response.headers["Cache-Control"]=="private, no-store"
    finally:db.engine.dispose()
