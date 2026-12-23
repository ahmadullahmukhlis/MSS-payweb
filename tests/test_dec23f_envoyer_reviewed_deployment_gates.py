import pytest
from pyweb.envoyer_health import *
@pytest.fixture
def releases(tmp_path):
    (tmp_path/"releases").mkdir()
    for name in ("old","new"):
        p=tmp_path/"releases"/name;p.mkdir();(p/"app.py").write_text("ok")
    r=Releases(tmp_path);r.activate("old",check=lambda p:True);return r
def yes(*args): return True
def test_callbacks():
    assert deployment_callbacks([yes])==(yes,)
def test_checks():
    assert all_release_checks(yes,lambda p:False)(None) is False
def test_files(releases):
    assert release_file_check(["app.py"])(releases.target("new"))
def test_preview(releases):
    assert deployment_preview(releases,"new",check=yes)["ready"]
def test_digest(releases):
    assert len(deployment_plan_digest(deployment_preview(releases,"new",check=yes)))==64
def test_review(releases):
    assert deployment_review(releases,"new",check=yes)["plan"]["previous"]=="old"
def test_deploy(releases):
    with pytest.raises(RuntimeError): deploy_if_current(releases,"new",expected="other",prepare=yes,restart=yes,healthy=yes)
    with pytest.raises(RuntimeError): deploy_if_current(releases,"new",expected="old",prepare=yes,restart=yes,healthy=lambda p:p.name=="old")
    assert releases.active()=="old"
def test_reviewed(releases):
    review=deployment_review(releases,"new",check=yes)
    assert deploy_reviewed(releases,review["plan"],digest=review["digest"],prepare=yes,restart=yes,healthy=yes)["active"]=="new"
def test_gate(releases):
    assert deployment_health_gate(releases,"new",[yes])
def test_chain(releases):
    assert deployment_chain(releases,"new",expected="old",prepare_checks=[yes],restart=yes,health_checks=[yes])["active"]=="new"
