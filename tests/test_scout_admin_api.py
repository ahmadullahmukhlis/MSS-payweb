from copy import deepcopy
from unittest.mock import Mock
import pytest
import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.scout import MeiliEngine
from pyweb.scout_admin_api import scout_admin_router

ROOT="/search/admin"
BEFORE={"searchableAttributes":["name"],"filterableAttributes":[],"sortableAttributes":[]}
TARGET={"searchable":["name"],"filterable":["price"],"sortable":["price"]}

@pytest.fixture
def setup():
    engine=object.__new__(MeiliEngine)
    engine.index="products";engine.fields=frozenset({"id","name","price"})
    settings=deepcopy(BEFORE)
    def call(method,path,**options):
        if method=="GET" and path.endswith("/settings"):return deepcopy(settings)
        if method=="PATCH":return {"taskUid":12}
        return {"uid":int(path.split("/")[-1]),"indexUid":"products","status":"succeeded"}
    engine._call=Mock(side_effect=call)
    policy=Mock(return_value=True)
    app=FastAPI()
    app.include_router(scout_admin_router(engine,lambda:1,policy))
    with TestClient(app) as c:yield c,engine,settings,policy

def review(c,target=TARGET):
    return c.post(ROOT+"/settings/review",json=target)

def apply(c,plan,target=TARGET,confirmed=True):
    return c.post(ROOT+"/settings/apply",json={**target,"expected":plan["expected"],"target":plan["target"],"confirmed":confirmed})

def test_read_private(setup):
    c,e,s,p=setup;r=c.get(ROOT+"/settings")
    assert r.json()==BEFORE and r.headers["Cache-Control"]=="private, no-store"

def test_review_no_mutation(setup):
    c,e,s,p=setup;r=review(c)
    assert r.status_code==200 and r.json()["changes"]["filterableAttributes"]["added"]==["price"]
    assert [call.args[0] for call in e._call.call_args_list]==["GET"]

def test_apply_task(setup):
    c,e,s,p=setup;plan=review(c).json()
    r=apply(c,plan)
    assert r.status_code==202 and r.json()=={"task":12,"submitted":True}
    assert e._call.call_args.args==("PATCH","/indexes/products/settings")

def test_stale_plan(setup):
    c,e,s,p=setup;plan=review(c).json();s["searchableAttributes"]=["id","name"]
    assert apply(c,plan).status_code==409
    assert all(call.args[0]=="GET" for call in e._call.call_args_list)

def test_noop(setup):
    c,e,s,p=setup;target={"searchable":["name"]}
    plan=review(c,target).json()
    assert apply(c,plan,target).json()=={"task":None,"submitted":False}

def test_confirmation_and_digest(setup):
    c,e,s,p=setup;plan=review(c).json();e._call.reset_mock()
    assert apply(c,plan,confirmed=False).status_code==403
    assert apply(c,{**plan,"target":"0"*64}).status_code==422
    e._call.assert_not_called()

def test_policy(setup):
    c,e,s,p=setup;p.return_value=False
    assert review(c).status_code==403
    assert c.get(ROOT+"/settings").status_code==403
    e._call.assert_not_called()

def test_unknown_field(setup):
    c,e,s,p=setup
    assert review(c,{"searchable":["unknown"]}).status_code==422
    e._call.assert_not_called()

def test_tasks_and_duplicate_selection(setup):
    c,e,s,p=setup
    assert c.post(ROOT+"/tasks/status",json={"identities":[2,1]}).json()["successful"]
    assert c.post(ROOT+"/tasks/status",json={"identities":[1,1]}).status_code==422
    assert c.post(ROOT+"/tasks/status",json={"identities":[True]}).status_code==422

def test_provider_error_is_private(setup):
    c,e,s,p=setup;e._call.side_effect=httpx.ReadTimeout("private detail")
    r=c.get(ROOT+"/settings")
    assert r.status_code==504 and "private detail" not in r.text
