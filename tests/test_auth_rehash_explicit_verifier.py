from types import SimpleNamespace
from pyweb.auth_password_rehash_workflow import upgrade_hash,rehash_status

class Session:
    def get(self,*args):return SimpleNamespace(password_hash="old")
    def execute(self,*args):raise AssertionError("unexpected password hash write")

def test_invalid_adapter_results():
    hasher=SimpleNamespace(verify=lambda *args:1,check_needs_rehash=lambda *args:False,hash=lambda *args:"new")
    assert upgrade_hash(Session(),1,"password",hasher) is False
    assert rehash_status(hasher,"old","password")=="invalid"
    hasher.verify=lambda *args:True
    hasher.check_needs_rehash=lambda *args:"yes"
    assert upgrade_hash(Session(),1,"password",hasher) is False
    assert rehash_status(hasher,"old","password")=="invalid"
    hasher.check_needs_rehash=lambda *args:True
    hasher.hash=lambda *args:"old"
    assert upgrade_hash(Session(),1,"password",hasher) is False
