from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, Depends, HTTPException
from fastapi.testclient import TestClient
from pyweb.auth_password_confirmation_dependency import (
    Confirmation, confirm_password, confirmation_dependency, confirmation_execute,
    confirmation_identity, confirmation_password_value, confirmation_rate_key,
    confirmation_authorized,
)


class Limiter:
    def __init__(self, decision=True):
        self.decision = decision
        self.keys = []

    def allow(self, key):
        self.keys.append(key)
        return self.decision


def fake(*, result=True, exists=True, limiter=None):
    calls = []
    @contextmanager
    def transaction():
        yield SimpleNamespace(get=lambda model, uid: SimpleNamespace(password_hash="hash") if exists else None)
    def verify(digest, password):
        calls.append((digest, password))
        if isinstance(result, Exception):
            raise result
        return result
    return SimpleNamespace(db=SimpleNamespace(transaction=transaction),
                           hasher=SimpleNamespace(verify=verify), dummy="dummy",
                           limiter=limiter or Limiter(), current_user=lambda: {"id": 1}), calls


def test_legacy_dependency_strict_boolean():
    auth, calls = fake(result=1)
    app = FastAPI()
    @app.post("/")
    def endpoint(user=Depends(confirm_password(auth))):
        return user
    response = TestClient(app).post("/", json={"password": "test"})
    assert response.status_code == 403
    assert response.headers["cache-control"] == "no-store"


def test_legacy_dependency_success():
    auth, _ = fake()
    app = FastAPI()
    @app.post("/")
    def endpoint(user=Depends(confirm_password(auth))):
        return user
    assert TestClient(app).post("/", json={"password": "test"}).json() == {"id": 1}


def test_identity_bounds_and_privacy():
    for value in (True, 0, -1, 2**63, "1"):
        with pytest.raises(HTTPException) as error:
            confirmation_identity({"id": value})
        assert error.value.status_code == 401 and error.value.headers["Cache-Control"] == "no-store"


def test_rate_key_bounds():
    for value in (0, True, 2**63):
        with pytest.raises(ValueError):
            confirmation_rate_key(value)


def test_invalid_encoding_and_empty_construct():
    for value in ("", chr(0xd800), "x"*257):
        with pytest.raises(HTTPException) as error:
            confirmation_password_value(Confirmation.model_construct(password=value))
        assert error.value.status_code == 422


def test_invalid_password_preflight():
    auth, calls = fake()
    with pytest.raises(HTTPException):
        confirmation_execute(auth, {"id": 1}, Confirmation.model_construct(password=""))
    assert not auth.limiter.keys and not calls


def test_async_limiter_fails_closed():
    class AsyncLimiter:
        async def allow(self, key):
            return True
    auth, calls = fake(limiter=AsyncLimiter())
    with pytest.raises(HTTPException) as error:
        confirmation_execute(auth, {"id": 1}, Confirmation(password="test"))
    assert error.value.status_code == 503 and not calls


def test_verifier_backend_failure_private():
    auth, _ = fake(result=RuntimeError("sensitive backend message"))
    with pytest.raises(HTTPException) as error:
        confirmation_execute(auth, {"id": 1}, Confirmation(password="test"))
    assert error.value.status_code == 503 and "sensitive" not in error.value.detail


def test_missing_account_dummy_verification():
    auth, calls = fake(exists=False)
    with pytest.raises(HTTPException) as error:
        confirmation_execute(auth, {"id": 1}, Confirmation(password="test"))
    assert error.value.status_code == 403 and calls == [("dummy", "test")]


def test_configuration_and_policy():
    auth, calls = fake()
    with pytest.raises(TypeError):
        confirmation_dependency(auth, limiter=object())
    with pytest.raises(ValueError):
        confirmation_dependency(auth, namespace="invalid namespace")
    with pytest.raises(HTTPException) as error:
        confirmation_authorized(auth, {"id": 1}, Confirmation(password="test"), lambda user: False)
    assert error.value.status_code == 403 and error.value.headers["Cache-Control"] == "no-store"
    assert not calls
