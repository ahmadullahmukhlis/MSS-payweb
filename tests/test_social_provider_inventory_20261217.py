import pytest
from pyweb import auth_social_linked_identities_list as m
from types import SimpleNamespace
from contextlib import nullcontext
from sqlalchemy.engine import IteratorResult, SimpleResultMetaData
def auth(rows):
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:IteratorResult(SimpleResultMetaData(['provider']), iter((row,) for row in rows)).scalars()))))
def allow(a,u):return a==u

def test_validate_provider():
    with pytest.raises(ValueError):m.validate_provider("bad/provider")

def test_normalize_providers():
    assert m.normalize_providers(["github","github","google"])==("github","google")

def test_authorized_providers():
    assert m.authorized_providers(auth(["github"]),1,actor=1,authorize=allow)==("github",)

def test_missing_providers():
    assert m.missing_providers(["github"],["google"])==("google",)

def test_unexpected_providers():
    assert m.unexpected_providers(["github"],["google"])==("github",)

def test_is_linked():
    assert m.is_linked(["github"],"github")

def test_provider_changes():
    assert m.provider_changes(["github"],["google"])["added"]==("google",)

def test_provider_report():
    assert m.provider_report(["github"],required=["google"])["missing"]==("google",)

def test_require_provider_policy():
    with pytest.raises(PermissionError):m.require_provider_policy(["github"],allowed=[])

def test_authorized_provider_report():
    assert m.authorized_provider_report(auth(["github"]),1,actor=1,authorize=allow)["count"]==1
