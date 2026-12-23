from pyweb.auth_bearer_token_expiry_endpoint import *
from types import SimpleNamespace
import pytest
class Session:
    def get(self,model,key): return SimpleNamespace(user_id=1,expires=100)

def test_token_expiry_timestamp():
    assert token_expiry_timestamp(100)==100

def test_token_lifetime():
    assert token_lifetime(100,90)=={"expires_at":100,"expires_in":10}

def test_token_expired():
    assert token_expired(100,100)

def test_token_require_live():
    assert token_require_live(100,90)["expires_in"]==10

def test_token_require_remaining():
    assert token_require_remaining(100,90,minimum=10)["expires_in"]==10

def test_token_owner_lifetime():
    assert token_owner_lifetime(SimpleNamespace(user_id=1,expires=100),1,90)["expires_in"]==10

def test_token_lookup_lifetime():
    assert token_lookup_lifetime(Session(),SimpleNamespace(digest=lambda v:v),HTTPAuthorizationCredentials(scheme="Bearer",credentials="token"),{"id":1},now=90)["expires_in"]==10

def test_token_lifetime_response():
    assert token_lifetime_response(token_lifetime(100,90)).headers["cache-control"]=="no-store"

def test_token_lifetime_dependency():
    assert callable(token_lifetime_dependency(SimpleNamespace(bearer=lambda:None,current_user=lambda:None)))

def test_strict_lifetime_router():
    assert len(strict_lifetime_router(SimpleNamespace(bearer=lambda:None,current_user=lambda:None)).routes)==1
