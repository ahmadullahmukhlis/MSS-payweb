import pytest
from pyweb import auth_social_linked_identities_list as m
from types import SimpleNamespace
from contextlib import nullcontext
from sqlalchemy.engine import IteratorResult, SimpleResultMetaData
from fastapi import FastAPI
from fastapi.testclient import TestClient
def auth(rows=("github",)):
    s=SimpleNamespace(scalars=lambda q:IteratorResult(SimpleResultMetaData(['provider']), iter((row,) for row in rows)).scalars())
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(s)),current_user=lambda:{"id":1})

def test_validate_identity_owner():
    with pytest.raises(ValueError):m.validate_identity_owner(False)

def test_validate_provider():
    with pytest.raises(ValueError):m.validate_provider("BAD!")

def test_normalize_providers():
    assert m.normalize_providers(["google","github","google"])==("github","google")

def test_linked_providers():
    assert m.linked_providers(auth(),1)==("github",)

def test_provider_comparison():
    assert m.provider_comparison(["github"],["google"])["linked_unconfigured"]==("github",)

def test_provider_readiness():
    assert m.provider_readiness(["github"],["github"])["has_configured_link"]

def test_provider_changes():
    assert m.provider_changes(["github"],["google"])["unlinked"]==("github",)

def test_authorized_providers():
    with pytest.raises(PermissionError):m.authorized_providers(None,1,actor=1,authorize=lambda *a:False)

def test_authorized_provider_report():
    assert m.authorized_provider_report(auth(),1,["github"],actor=1,authorize=lambda *a:True)["linked_count"]==1

def test_provider_readiness_router():
    a=FastAPI();a.include_router(m.provider_readiness_router(auth(),["github","google"]));r=TestClient(a).get("/auth/social/identity-readiness");assert r.json()["available_unlinked"]==["google"] and r.headers["cache-control"]=="no-store"
