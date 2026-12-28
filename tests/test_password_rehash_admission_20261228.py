import pytest
from types import SimpleNamespace as N
from pyweb import auth_password_rehash_workflow as m

class Session:
    def __init__(self):self.stored="old";self.writes=0
    def get(self,*a):return N(password_hash=self.stored)
    def in_transaction(self):return True
    def execute(self,*a):self.writes+=1;return N(rowcount=1)
def hasher(**options):
    return N(**{"verify":lambda *_:True,"check_needs_rehash":lambda _:True,"hash":lambda _:"new",**options})

def test_legacy_and_checked_invalid_new_hash():
    for value in ("old","",None,"x"*4097):
        s=Session()
        assert not m.upgrade_hash(s,1,"pw",hasher(hash=lambda _:value))
        assert m.rehash_upgrade_outcome(s,1,"pw",hasher(hash=lambda _:value))["state"]=="invalid"
        assert s.writes==0

def test_current_hash_change_during_verification():
    s=Session()
    def verify(*args):s.stored="changed";return True
    assert m.rehash_upgrade_outcome(s,1,"pw",hasher(verify=verify,check_needs_rehash=lambda _:False))["state"]=="conflict"

def test_hasher_and_observer_preflight():
    async def verify(*args):return True
    with pytest.raises(TypeError):m.upgrade_hash(Session(),1,"pw",hasher(verify=verify))
    with pytest.raises(TypeError):m.rehash_observed_login(None,1,"pw",hasher(),None)

def test_hash_budget_before_verify():
    s=Session();s.stored="x"*4097
    assert not m.upgrade_hash(s,1,"pw",hasher(verify=lambda *_:pytest.fail("verify")))

def test_outcome_requires_actual_boolean():
    with pytest.raises(PermissionError):m.rehash_require_verified({"state":"current","verified":1,"changed":False})
    with pytest.raises(PermissionError):m.rehash_require_verified(None)
