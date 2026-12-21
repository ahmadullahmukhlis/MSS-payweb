from contextlib import contextmanager
from types import SimpleNamespace
class Auth:
    def __init__(self,verified): self.db=self;self.verified=verified
    def current_user(self): return {'id':1}
    @contextmanager
    def transaction(self): yield self
    def get(self,model,key): return SimpleNamespace(verified=int(self.verified))
from pyweb.auth_verified_email_dependency import verification_user_id, verification_status, verification_require, verification_dependency, verification_status_dependency, verification_status_router, verification_authorized_status, verification_protected_handler, verification_with_policy, verification_private_response

def test_verification_user_id():
    assert verification_user_id({'id':1})==1


def test_verification_status():
    assert verification_status(Auth(True),1)


def test_verification_require():
    assert verification_require(Auth(True),{'id':1})=={'id':1}


def test_verification_dependency():
    assert verification_dependency(Auth(True))({'id':1})=={'id':1}


def test_verification_status_dependency():
    assert verification_status_dependency(Auth(False))({'id':1})=={'verified':False}


def test_verification_status_router():
    assert verification_status_router(Auth(True)).routes[0].path=='/auth/email/verification-status'


def test_verification_authorized_status():
    assert verification_authorized_status(Auth(True),1,1,lambda a,b:a==b)


def test_verification_protected_handler():
    assert verification_protected_handler(Auth(True),lambda user:user['id'])({'id':1})==1


def test_verification_with_policy():
    assert verification_with_policy(Auth(True),lambda u:True)({'id':1})=={'id':1}


def test_verification_private_response():
    assert verification_private_response(Auth(True),{'id':1}).body==b'{"verified":true}'
