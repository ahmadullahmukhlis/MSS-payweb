from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.social import SocialIdentity
from pyweb.auth_social_linked_identities_list import identities_router

def test_identities():
    db=Database("sqlite://")
    for model in (User,SocialIdentity):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:
        a=User.create(s,email="a@example.org",password_hash="test").id
        b=User.create(s,email="b@example.org",password_hash="test").id
        s.add_all([SocialIdentity(provider="google",subject="a",user_id=a),SocialIdentity(provider="github",subject="b",user_id=b)])
    app=FastAPI()
    app.include_router(identities_router(auth))
    assert TestClient(app).get("/auth/social/identities").status_code==401
    app.dependency_overrides[auth.current_user]=lambda:{"id":a}
    response=TestClient(app).get("/auth/social/identities")
    assert response.json()=={"providers":["google"]}
    assert response.headers["cache-control"]=="no-store"
