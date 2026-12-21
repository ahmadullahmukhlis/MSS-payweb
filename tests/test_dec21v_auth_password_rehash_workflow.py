import pytest
from types import SimpleNamespace
from contextlib import contextmanager
from pyweb.auth_password_rehash_workflow import *
class Hasher:
    def verify(self,old,password): return password=="ok"
    def check_needs_rehash(self,old): return old=="old"
    def hash(self,password): return "new"
class Session:
    def get(self,*args): return SimpleNamespace(password_hash="old")
    def execute(self,*args): return SimpleNamespace(rowcount=1)
def test_policy():
    with pytest.raises(ValueError): rehash_validate_policy(True,100)
def test_password():
    with pytest.raises(ValueError): rehash_validate_password("é",max_password_bytes=1)
def test_hasher():
    with pytest.raises(TypeError): rehash_validate_hasher(object())
def test_verify(): assert not rehash_verify(Hasher(),"old","wrong")
def test_status(): assert rehash_status(Hasher(),"old","ok")=="upgrade"
def test_prepare(): assert rehash_prepare(Hasher(),"current","ok")==("current",None)
def test_cas(): assert rehash_compare_exchange(Session(),1,"old","new")
def test_upgrade(): assert rehash_upgrade_checked(Session(),1,"ok",Hasher())
def test_transaction():
    class DB:
        @contextmanager
        def transaction(self): yield Session()
    assert rehash_upgrade_transaction(DB(),1,"ok",Hasher())
def test_report(): assert rehash_policy_report()["compare_exchange"]
