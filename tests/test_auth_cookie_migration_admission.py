import pytest
from starlette.responses import Response
from pyweb.http_cookie_prefix_policy import (
    auth_cookie_read_rotation,auth_cookie_rotate,auth_cookie_clear_all,
    auth_cookie_migrate,auth_cookie_rotation_policy,
)

P={"name":"__Host-current","previous_names":["__Host-old"]}
def migrate(r,headers,**opts):
    return auth_cookie_migrate(r,headers,P,**{"actor":1,"authorize":lambda *a:True,
        "reissue":lambda a,v:"newtoken",**opts})

def test_empty_competing_cookie_denied():
    with pytest.raises(PermissionError):
        auth_cookie_read_rotation(["__Host-current=ok; __Host-old="],P)

def test_empty_only_denied():
    with pytest.raises(PermissionError):auth_cookie_read_rotation(["__Host-old="],P)

def test_case_normalization():
    assert auth_cookie_rotation_policy("__Host-current",[],samesite="LAX")["samesite"]=="lax"

def test_rotation_no_store():
    r=Response()
    auth_cookie_rotate(r,value="ok",policy=P)
    assert r.headers["Cache-Control"]=="no-store"

def test_clear_no_store():
    r=Response()
    auth_cookie_clear_all(r,P)
    assert r.headers["Cache-Control"]=="no-store"

def test_migration_rotates_and_retires():
    r=Response();result=migrate(r,["__Host-old=old"])
    assert result=={"name":"__Host-current","rotated":True}
    assert len(r.headers.getlist("set-cookie"))==2
    assert r.headers["Cache-Control"]=="no-store"

def test_current_no_reissue():
    r=Response()
    assert not migrate(r,["__Host-current=ok"],reissue=lambda *a:pytest.fail("unexpected"))["rotated"]
    assert not r.headers.getlist("set-cookie")

def test_denial_before_reissue():
    r=Response()
    with pytest.raises(PermissionError):
        migrate(r,["__Host-old=old"],authorize=lambda *a:False,reissue=lambda *a:pytest.fail("unexpected"))
    assert not r.headers.getlist("set-cookie")

def test_invalid_reissue_no_mutation():
    r=Response()
    for value in ("","bad;value"):
        with pytest.raises(ValueError):migrate(r,["__Host-old=old"],reissue=lambda *a:value)
    assert not r.headers.getlist("set-cookie")

def test_invalid_budget_and_async_policy():
    r=Response()
    with pytest.raises(ValueError):migrate(r,["__Host-old=old"],max_age=True)
    async def policy(*a):return True
    with pytest.raises(TypeError):migrate(r,["__Host-old=old"],authorize=policy)
    assert not r.headers.getlist("set-cookie")
