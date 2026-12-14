import secrets
import time
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from sqlalchemy import delete
import pytest
from pyweb import Database
from pyweb.auth import Auth, User, Token
from pyweb.security import digest
from pyweb.sanctum import ScopedToken, ScopedTokens

def test_abilities_parent_revocation_and_no_unrestricted_fallback(tmp_path):
    db = Database('sqlite:///' + str(tmp_path/'tokens.db'))
    for model in (User,Token,ScopedToken):
        model.__table__.create(db.engine)
    auth = Auth(db)
    parent = secrets.token_urlsafe(32)
    with db.transaction() as s:
        user = User.create(s,email='a@example.org',password_hash='not-used')
        owner = user.id
        s.add(Token(digest=digest(parent),user_id=owner,expires=int(time.time())+3600))
    service = ScopedTokens(db,['orders:read','orders:write'])
    issued = service.issue(owner,parent,['orders:read'])
    with pytest.raises(PermissionError):
        service.issue(owner,parent,['admin'])
    app=FastAPI()
    app.include_router(auth.router)
    @app.get('/read')
    def read(user=Depends(service.require('orders:read'))): return user
    @app.get('/write')
    def write(user=Depends(service.require('orders:write'))): return user
    try:
        with TestClient(app) as c:
            h={'Authorization':'Bearer '+issued['token']}
            assert c.get('/read',headers=h).json()['id']==owner
            assert c.get('/write',headers=h).status_code==403
            assert c.get('/auth/me',headers=h).status_code==401
            assert not service.revoke(owner+1,issued['id'])
            assert service.revoke(owner,issued['id'])
            assert c.get('/read',headers=h).status_code==401
            second=service.issue(owner,parent,['orders:read'])
            with db.transaction() as s:s.execute(delete(Token).where(Token.digest==digest(parent)))
            assert c.get('/read',headers={'Authorization':'Bearer '+second['token']}).status_code==401
    finally:
        db.engine.dispose()
