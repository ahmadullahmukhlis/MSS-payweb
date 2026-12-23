import pytest
from pyweb.envoyer import Releases
@pytest.fixture
def r(tmp_path):
    (tmp_path/'releases').mkdir()
    for n in ('v1','v2'):(tmp_path/'releases'/n).mkdir()
    return Releases(tmp_path)

def test_names(r):
    assert r.names()==('v1','v2')

def test_has_release(r):
    assert r.has_release('v1') and not r.has_release('unknown')

def test_inactive_releases(r):
    r.activate('v1',check=lambda p:True)
    assert r.inactive_releases()==('v2',)

def test_release_report(r):
    assert r.release_report()[0]=={'name':'v1','active':False}

def test_require_active(r):
    with pytest.raises(RuntimeError):r.require_active()

def test_check_release(r):
    assert r.check_release('v1',lambda p:p.is_dir())

def test_check_inventory(r):
    assert r.check_inventory(lambda p:p.name=='v1')=={'v1':True,'v2':False}

def test_activation_plan(r):
    assert r.activation_plan('v2')=={'previous':None,'target':'v2'}

def test_activate_if_current(r):
    r.activate('v1',check=lambda p:True)
    assert r.activate_if_current('v2',expected='v1',check=lambda p:True)=='v1'
    with pytest.raises(RuntimeError):r.activate_if_current('v1',expected='v1',check=lambda p:True)

def test_rollback_candidates(r):
    r.activate('v1',check=lambda p:True)
    assert r.rollback_candidates(lambda p:True)==('v2',)
