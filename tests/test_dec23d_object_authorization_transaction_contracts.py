from pyweb.security_object_authorization_dependency import *
import pytest
from types import SimpleNamespace
from contextlib import contextmanager
class DB:
    @contextmanager
    def transaction(self): yield object()
A=SimpleNamespace(db=DB(),current_user=lambda:{"id":1})
def load(s,i): return {"id":i,"owner":1} if i>0 else None
def allow(u,o): return u["id"]==o["owner"]

def test_object_identity():
    assert object_identity(1)==1

def test_object_access():
    assert object_access(None,1,{"id":1},load,allow)["id"]==1

def test_object_access_project():
    assert object_access_project(None,1,{"id":1},load,allow,lambda o:o["id"])==1

def test_object_project_dependency():
    assert object_project_dependency(A,load,allow,lambda o:o["id"])(1,{"id":1})==1

def test_object_identity_batch():
    assert object_identity_batch([1,2])==(1,2)

def test_object_access_batch():
    assert len(object_access_batch(None,[1,2],{"id":1},load,allow))==2

def test_object_project_batch():
    assert object_project_batch(None,[1,2],{"id":1},load,allow,lambda o:o["id"])==(1,2)

def test_object_policy_all():
    assert object_policy_all(allow,lambda u,o:True)({"id":1},{"owner":1})

def test_object_policy_any():
    assert object_policy_any(allow,lambda u,o:False)({"id":1},{"owner":1})

def test_object_owner_policy():
    assert object_owner_policy("owner")({"id":1},{"owner":1})
