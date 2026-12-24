from collections import Counter
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from pyweb.folio_navigation import Navigation,NavItem
from pyweb.page_routes import page_router

def setup(tmp_path):
    for name in ("index","parent","child","other"):
        (tmp_path/(name+".html")).write_text("hello")
    return [NavItem("pages.child","Child",parent="pages.parent"),
            NavItem("pages.parent","Parent",parent="pages.index"),
            NavItem("pages.index","Home"),NavItem("pages.other","Other")]

def test_context_checks_each_visible_page_once(tmp_path):
    items=setup(tmp_path)
    calls=Counter()
    def authorize(request,page,params):
        calls[page.name]+=1
        return page.name!="pages.other"
    nav=Navigation(tmp_path,items,authorize=authorize)
    request=SimpleNamespace(url_for=lambda name,**kw:SimpleNamespace(path="/" if name=="pages.index" else "/"+name.split(".")[-1]))
    context=nav.context(request,active="pages.child")
    assert [n["name"] for n in context["navigation"]]==["pages.child","pages.parent","pages.index"]
    assert [n["name"] for n in context["breadcrumbs"]]==["pages.index","pages.parent","pages.child"]
    assert all(count==1 for count in calls.values())
    context["navigation"][0]["label"]="changed"
    assert context["breadcrumbs"][-1]["label"]=="Child"
    nav.context(request,active="pages.child")
    assert all(count==2 for count in calls.values())

def test_denied_parent_prevents_child_check(tmp_path):
    items=setup(tmp_path)
    calls=[]
    def authorize(request,page,params):
        calls.append(page.name)
        return page.name!="pages.parent"
    nav=Navigation(tmp_path,items,authorize=authorize)
    request=SimpleNamespace(url_for=lambda name,**kw:SimpleNamespace(path="/" if name=="pages.index" else "/"+name.split(".")[-1]))
    assert nav.context(request,active="pages.child")["breadcrumbs"]==()
    assert "pages.child" not in calls

@pytest.mark.parametrize("value",[1,"yes",None,False])
def test_base_page_router_requires_explicit_true(tmp_path,value):
    setup(tmp_path)
    app=FastAPI()
    app.include_router(page_router(tmp_path,authorize=lambda *a:value))
    assert TestClient(app).get("/").status_code==404
