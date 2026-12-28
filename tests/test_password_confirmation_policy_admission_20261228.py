import asyncio
import threading
from contextlib import nullcontext
from types import SimpleNamespace as N
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from pyweb import auth_password_confirmation_dependency as m

def auth():
    return N(limiter=N(allow=lambda _:True),db=N(transaction=lambda:nullcontext(N(get=lambda *_:N(password_hash="hash")))),
             hasher=N(verify=lambda *_:True),dummy="dummy",current_user=lambda:{"id":1})

def test_confirmation_model_strict_and_private_repr():
    data=m.Confirmation(password="private-value")
    assert "private-value" not in repr(data)
    for payload in ({"password":1},{"password":"x","extra":True}):
        with pytest.raises(ValidationError):m.Confirmation(**payload)

def test_constructed_invalid_password():
    with pytest.raises(HTTPException) as e:m.confirmation_password_value(m.Confirmation.model_construct(password=1))
    assert e.value.status_code==422

def test_direct_verify_validates_before_storage():
    a=auth()
    a.db.transaction=lambda:pytest.fail("must not query")
    with pytest.raises(ValueError):m.confirmation_verify(a,True,"x")
    with pytest.raises(HTTPException):m.confirmation_verify(a,1,"")

def test_storage_failure_is_redacted():
    a=auth()
    def fail():raise RuntimeError("private-storage")
    a.db.transaction=fail
    with pytest.raises(HTTPException) as e:m.confirmation_verify(a,1,"x")
    assert e.value.status_code==503 and "private-storage" not in e.value.detail

def test_policy_configuration_validated_at_registration():
    with pytest.raises(TypeError):m.confirmation_policy_dependency(auth(),lambda _:True,limiter=object())
    with pytest.raises(ValueError):m.confirmation_policy_dependency(auth(),lambda _:True,namespace="invalid space")

def test_policy_failure_is_redacted():
    def fail(user):raise RuntimeError("private-policy")
    with pytest.raises(HTTPException) as e:m.confirmation_authorized(auth(),{"id":1},m.Confirmation(password="x"),fail)
    assert e.value.status_code==503 and e.value.headers["Cache-Control"]=="no-store"

def test_sync_policy_runs_off_event_loop():
    async def check():
        main=threading.get_ident()
        dep=m.confirmation_async_policy_dependency(auth(),lambda user:threading.get_ident()!=main)
        assert await dep(m.Confirmation(password="x"),{"id":1})=={"id":1}
    asyncio.run(check())
