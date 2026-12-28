import time
from http.cookies import SimpleCookie
from fastapi import Response
import pytest
from pyweb.auth import User
from pyweb.database import Database
from pyweb.security import BrowserSession,Sessions,digest

@pytest.fixture
def db():
    db=Database("sqlite://")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,BrowserSession.__table__])
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (7,8)])
            s.flush()
            for raw,uid in (("a"*43,7),("b"*43,8),("old",7)):
                s.add(BrowserSession(digest=digest(raw),user_id=uid,csrf="x"*64,expires=int(time.time())+600))
        yield db
    finally:
        db.dispose()

def rotate(db,previous,uid=7):
    response=Response()
    with db.transaction() as s:
        csrf=Sessions(db).create(s,uid,response,previous=previous)
    cookie=SimpleCookie()
    cookie.load(response.headers["set-cookie"])
    raw=cookie["pyweb_session"].value
    assert len(raw)==43 and len(csrf)==43
    assert cookie["pyweb_session"]["httponly"]
    assert cookie["pyweb_session"]["secure"]
    with db.transaction() as s:
        row=s.get(BrowserSession,digest(raw))
        assert row.user_id==uid and row.csrf==digest(csrf)
    return raw

def test_rotation_fences_previous_token_to_account(db):
    raw=rotate(db,"b"*43)
    with db.transaction() as s:
        assert s.get(BrowserSession,digest("b"*43)).user_id==8
        assert s.get(BrowserSession,digest("a"*43)).user_id==7
    replacement=rotate(db,"a"*43)
    assert replacement!=raw
    with db.transaction() as s:
        assert s.get(BrowserSession,digest("a"*43)) is None
        assert s.get(BrowserSession,digest("b"*43)).user_id==8
    with db.transaction() as s:
        with pytest.raises(ValueError):
            Sessions(db).create(s,True,Response())

def test_rotation_ignores_malformed_previous_token(db):
    rotate(db,"old")
    with db.transaction() as s:
        assert s.get(BrowserSession,digest("old")).user_id==7
