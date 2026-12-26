import base64
from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from starlette.requests import Request
from pyweb.auth import Auth,User,Token
from pyweb.security import digest
import time
from pyweb.database import Database
from pyweb.fortify_install import recent_auth_key_from_env,install_fortify

KEY=base64.urlsafe_b64encode(b"a"*32).decode()
OTHER=base64.urlsafe_b64encode(b"b"*32).decode()

def test_key_precedence_and_domain_separation():
    derived=recent_auth_key_from_env({"APP_KEY":KEY})
    assert len(derived)==32 and derived!=b"a"*32
    assert derived==recent_auth_key_from_env({"APP_KEY":KEY})
    assert derived!=recent_auth_key_from_env({"APP_KEY":OTHER})
    assert recent_auth_key_from_env({"APP_KEY":KEY,"PYWEB_RECENT_AUTH_KEY":OTHER})==recent_auth_key_from_env({"APP_KEY":OTHER})
    assert recent_auth_key_from_env({}) is None
    with pytest.raises(ValueError):recent_auth_key_from_env({},required=True)

@pytest.mark.parametrize("bad",["","not-a-key",KEY.rstrip("="),KEY+"=",base64.urlsafe_b64encode(b"x"*31).decode()])
def test_invalid_config_fails_closed(bad):
    with pytest.raises(ValueError):recent_auth_key_from_env({"PYWEB_RECENT_AUTH_KEY":bad,"APP_KEY":KEY})

def request(token,proof=None):
    headers=[(b"authorization",("Bearer "+token).encode())]
    if proof:headers.append((b"x-recent-auth",proof.encode()))
    return Request({"type":"http","method":"GET","path":"/","headers":headers})

def test_cross_worker_confirmation_and_key_rotation(monkeypatch):
    monkeypatch.setenv("APP_KEY",KEY)
    monkeypatch.delenv("PYWEB_RECENT_AUTH_KEY",raising=False)
    db=Database("sqlite:///:memory:")
    User.__table__.create(db.engine)
    Token.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(User(id=1,email="account@example.test",password_hash="test-hash"))
    first=Auth(db);second=Auth(db)
    install_fortify(FastAPI(),first)
    install_fortify(FastAPI(),second)
    raw="x"*43
    with db.transaction() as s:s.add(Token(digest=digest(raw),user_id=1,expires=int(time.time())+900))
    with db.transaction() as s:proof=first.recent_auth.issue(request(raw),s.get(User,1))
    user={"id":1}
    assert second.recent_auth.status(request(raw,proof),user)["confirmed"]
    assert not second.recent_auth.status(request("y"*43,proof),user)["confirmed"]
    monkeypatch.setenv("PYWEB_RECENT_AUTH_KEY",OTHER)
    third=Auth(db);install_fortify(FastAPI(),third)
    assert not third.recent_auth.status(request(raw,proof),user)["confirmed"]
    db.dispose()

def test_production_requires_key_or_explicit_override(monkeypatch):
    monkeypatch.setenv("APP_ENV","production")
    for name in ("APP_KEY","PYWEB_RECENT_AUTH_KEY"):monkeypatch.delenv(name,raising=False)
    auth=Auth(Database("sqlite:///:memory:"))
    with pytest.raises(ValueError):install_fortify(FastAPI(),auth)
    assert install_fortify(FastAPI(),auth,recent_key=b"k"*32)
    auth.db.dispose()
