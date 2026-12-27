from contextlib import nullcontext
from types import SimpleNamespace as N
import pytest
from fastapi import FastAPI,HTTPException
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from fastapi.testclient import TestClient
from pyweb import auth_bearer_token_expiry_endpoint as m


def make_auth(user=None,row=None,error=None):
    seen=[]
    def get(model,key):
        seen.append(key)
        if error is not None:raise error
        return row if row is not None else N(user_id=1,expires=200)
    auth=N(bearer=HTTPBearer(),current_user=lambda:{'id':1} if user is None else user,
           db=N(transaction=lambda:nullcontext(N(get=get))),digest=lambda value:value)
    return auth,seen


def client_for(auth,**options):
    app=FastAPI();app.include_router(m.strict_lifetime_router(auth,**options))
    return TestClient(app)


@pytest.mark.parametrize('uid',[True,0,-1,2**63,'1'])
def test_invalid_owner_rejected_before_lookup(uid):
    auth,seen=make_auth(user={'id':uid})
    response=client_for(auth,clock=lambda:100).get('/auth/token/lifetime',headers={'Authorization':'Bearer abc'})
    assert response.status_code==401 and response.headers['cache-control']=='no-store'
    assert not seen


@pytest.mark.parametrize('token',['abc def','é','x'*513])
def test_invalid_token_syntax_before_lookup(token):
    auth,seen=make_auth()
    with pytest.raises(HTTPException) as exc:
        m.token_lookup_lifetime(N(get=lambda *a:seen.append(a)),auth,HTTPAuthorizationCredentials(scheme='Bearer',credentials=token),{'id':1},now=100)
    assert exc.value.status_code==401 and not seen


@pytest.mark.parametrize('clock',[True,-0.1,float('nan'),float('inf'),2**63,'100'])
def test_invalid_clock_is_private_service_failure(clock):
    auth,seen=make_auth()
    response=client_for(auth,clock=lambda:clock).get('/auth/token/lifetime',headers={'Authorization':'Bearer abc'})
    assert response.status_code==503 and response.headers['cache-control']=='no-store'
    assert not seen


def test_database_failure_is_redacted():
    auth,_=make_auth(error=RuntimeError('private-credential'))
    response=client_for(auth,clock=lambda:100).get('/auth/token/lifetime',headers={'Authorization':'Bearer abc'})
    assert response.status_code==503 and 'private-credential' not in response.text
    assert response.headers['vary']=='Authorization, Cookie'


def test_router_exposes_minimum_and_preserves_success():
    auth,_=make_auth()
    headers={'Authorization':'Bearer abc'}
    response=client_for(auth,clock=lambda:100.9,minimum=100).get('/auth/token/lifetime',headers=headers)
    assert response.status_code==200 and response.json()=={'expires_at':200,'expires_in':100}
    denied=client_for(auth,clock=lambda:100,minimum=101).get('/auth/token/lifetime',headers=headers)
    assert denied.status_code==401 and denied.headers['www-authenticate']=='Bearer'
    with pytest.raises(ValueError):m.strict_lifetime_router(auth,minimum=2**63)


def test_invalid_persisted_owner_and_timestamp():
    auth,_=make_auth(row=N(user_id=True,expires=200))
    headers={'Authorization':'Bearer abc'}
    assert client_for(auth,clock=lambda:100).get('/auth/token/lifetime',headers=headers).status_code==401
    auth,_=make_auth(row=N(user_id=1,expires='200'))
    assert client_for(auth,clock=lambda:100).get('/auth/token/lifetime',headers=headers).status_code==503
