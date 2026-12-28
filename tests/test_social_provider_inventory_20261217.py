import pytest
from pyweb import auth_social_linked_identities_list as m
from types import SimpleNamespace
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


def test_linked_providers_excludes_other_owner():
    assert m.linked_providers(auth([]), 1) == ()
    assert m.linked_providers(auth(['github']), 2) == ('foreign',)
