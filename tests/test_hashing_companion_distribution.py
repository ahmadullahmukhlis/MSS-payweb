import importlib
from pathlib import Path
import pytest
from argon2 import PasswordHasher
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/hashing/src"))
    return importlib.import_module("mss_pyweb_hashing")
@pytest.fixture
def passwords(pkg):return pkg.Passwords(PasswordHasher(time_cost=1,memory_cost=1024,parallelism=1))
def test_check(passwords):assert passwords.check("secret",passwords.make("secret"))
def test_wrong(passwords):assert not passwords.check("wrong",passwords.make("secret"))
def test_salt(passwords):assert passwords.make("secret")!=passwords.make("secret")
def test_rehash(passwords):assert not passwords.needs_rehash(passwords.make("secret"))
def test_old(passwords):
    old=PasswordHasher(time_cost=2,memory_cost=1024,parallelism=1).hash("secret")
    assert passwords.needs_rehash(old)
def test_malformed(passwords):assert not passwords.check("secret","bad")
def test_expensive(passwords):
    raw=passwords.make("secret").replace("m=1024","m=999999999")
    assert not passwords.check("secret",raw)
def test_empty(passwords):
    with pytest.raises(ValueError):passwords.make("")
def test_long(passwords):
    with pytest.raises(ValueError):passwords.make("x"*1025)
def test_unicode(passwords):assert passwords.check("سلام",passwords.make("سلام"))
