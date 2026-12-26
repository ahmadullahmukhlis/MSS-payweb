import asyncio
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.authorization_named_action_registry import ActionPolicy
from pyweb.authorization_bounded_actions import BoundedActions,AuthorizationUnavailable

def run(coro):return asyncio.run(coro)
def yes(*args):return True
def no(*args):return False
def fail(*args):raise RuntimeError("private")
def setup(**options):return BoundedActions({"read":ActionPolicy((yes,)),"write":ActionPolicy((no,))},**options)

def test_report():
    assert run(setup().report(["read","write","unknown"],"u"))=={"read":"allowed","write":"denied","unknown":"denied"}

def test_anonymous():
    assert not run(setup().permits("read",None))

def test_deny_priority():
    r=BoundedActions({"a":ActionPolicy((lambda *a:pytest.fail("allow called"),),(yes,))})
    assert not run(r.permits("a","u"))

def test_invalid_decision():
    r=BoundedActions({"a":ActionPolicy((yes,lambda *a:1),mode="any")})
    with pytest.raises(AuthorizationUnavailable):run(r.require("a","u"))

def test_provider_error():
    r=BoundedActions({"a":ActionPolicy((yes,fail),mode="any")})
    assert run(r.report(["a"],"u"))=={"a":"unavailable"}

def test_deadline():
    async def slow(*a):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:return True
    r=BoundedActions({"a":ActionPolicy((yes,)),"b":ActionPolicy((slow,))},seconds=.01)
    assert run(r.report(["a","b"],"u"))=={"a":"unavailable","b":"unavailable"}

def test_all_any():
    r=setup()
    assert run(r.require_any(["read","write"],"u"))=="read"
    with pytest.raises(PermissionError):run(r.require_all(["read","write"],"u"))

def test_guard_preflight():
    r=setup()
    invoke=r.guard(["read","write"],lambda *a:pytest.fail("unauthorized handler"))
    with pytest.raises(PermissionError):run(invoke("u"))

def test_inventory_isolated():
    rules={"a":ActionPolicy((yes,))}
    r=BoundedActions(rules);rules.clear()
    assert run(r.permitted("u"))==("a",)
    assert r.subset(["a"]).catalog()==r.catalog()

def test_http():
    r=BoundedActions({"yes":ActionPolicy((yes,)),"no":ActionPolicy((no,)),"error":ActionPolicy((fail,))})
    app=FastAPI()
    for name in ("yes","no","error"):
        def endpoint(user=Depends(r.dependency([name],lambda:"u"))):return {"ok":True}
        app.get("/"+name)(endpoint)
    with TestClient(app) as c:
        assert c.get("/yes").status_code==200
        assert c.get("/no").status_code==403
        assert c.get("/error").status_code==503
        assert c.get("/error").headers["cache-control"]=="private, no-store"
