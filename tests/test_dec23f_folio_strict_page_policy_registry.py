import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.folio_policies import *
def dependency(): return True
@pytest.fixture
def root(tmp_path):
    (tmp_path/"index.html").write_text("home")
    (tmp_path/"admin").mkdir()
    (tmp_path/"admin"/"index.html").write_text("admin")
    return tmp_path

def test_catalog(root):
    assert page_policy_catalog(root)=={"pages.index":"/","pages.admin":"/admin"}
def test_callbacks():
    with pytest.raises(ValueError): page_policy_callbacks([None])
def test_registry(root):
    with pytest.raises(ValueError): page_policy_registry(root,{"unknown":[dependency]})
def test_uncovered(root):
    assert set(page_policy_uncovered(root,{}))=={"pages.index","pages.admin"}
def test_require(root):
    assert page_policy_require(root,{"pages.admin":[dependency]},public=["pages.index"])
def test_merge(root):
    def second_dependency():return True
    assert page_policy_merge(root,{"pages.admin":[dependency]},{"pages.admin":[second_dependency]})["pages.admin"]==(dependency,second_dependency)
    with pytest.raises(ValueError,match="Duplicate page dependency"):
        page_policy_merge(root,{"pages.admin":[dependency]},{"pages.admin":[dependency]})
def test_prefix(root):
    assert page_policy_prefix(root,"/admin",[dependency])=={"pages.admin":(dependency,)}
def test_authorization():
    assert strict_page_authorization(lambda *a:1)(None,None,{}) is False
def test_router(root):
    app=FastAPI();app.include_router(protected_page_router(root,authorize=lambda *a:True,policies={"pages.admin":[dependency]},public=["pages.index"]))
    assert TestClient(app).get("/admin").status_code==200
def test_report(root):
    assert page_policy_report(root,{"pages.admin":[dependency]},public=["pages.index"])["ready"]
