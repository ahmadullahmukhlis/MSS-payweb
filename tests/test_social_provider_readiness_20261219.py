import pytest
from pyweb import auth_social_linked_identities_list as m
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from contextlib import contextmanager
from sqlalchemy import create_engine
from pyweb.auth import User
from pyweb.social import SocialIdentity


def auth(rows=("github",)):
    rows = tuple(dict.fromkeys(rows))

    @contextmanager
    def transaction():
        engine = create_engine("sqlite://")
        try:
            User.__table__.create(engine)
            SocialIdentity.__table__.create(engine)
            with engine.begin() as connection:
                connection.execute(User.__table__.insert(), [
                    {"id": 1, "email": "one@example.test", "password_hash": "test"},
                    {"id": 2, "email": "two@example.test", "password_hash": "test"},
                ])
                identities = [
                    {"provider": provider, "subject": f"one-{index}", "user_id": 1}
                    for index, provider in enumerate(rows)
                ]
                identities.append({"provider": "foreign", "subject": "two", "user_id": 2})
                connection.execute(SocialIdentity.__table__.insert(), identities)
                yield connection
        finally:
            engine.dispose()

    return SimpleNamespace(db=SimpleNamespace(transaction=transaction),
                           current_user=lambda: {"id": 1})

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
