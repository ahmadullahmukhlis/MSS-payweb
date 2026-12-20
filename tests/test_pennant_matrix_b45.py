import pytest
from pyweb.database import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_matrix import feature_matrix
@pytest.fixture
def flags():
    d=Database('sqlite://');FeatureAssignment.__table__.create(d.engine)
    f=Features(d,{'on':Feature(10000,lambda p:p=='alice'),'off':Feature(0)})
    Assignments(d).set('off','alice',True);Assignments(d).set('on','bob',True)
    yield f
    d.engine.dispose()
def run(f,subjects=('alice','bob'),names=('on','off'),**kw):
    opts=dict(resolve_subject=lambda a,s:s,authorize=lambda *a:True,include_reasons=True);opts.update(kw)
    return feature_matrix(f,1,subjects,names,**opts)

def test_rollout(flags):
    assert run(flags)['alice']['on']=={'enabled':True,'reason':'rollout'}

def test_override(flags):
    assert run(flags)['alice']['off']=={'enabled':True,'reason':'assignment'}

def test_eligibility_priority(flags):
    assert run(flags)['bob']['on']=={'enabled':False,'reason':'ineligible'}

def test_disabled_rollout(flags):
    assert run(flags)['bob']['off']=={'enabled':False,'reason':'rollout'}

def test_legacy(flags):
    assert run(flags,include_reasons=False)['alice']=={'on':True,'off':True}

def test_denied(flags):
    with pytest.raises(PermissionError):run(flags,authorize=lambda *a:False,resolve_subject=lambda *a:pytest.fail('resolver'))

def test_missing_subject(flags):
    with pytest.raises(PermissionError):run(flags,resolve_subject=lambda *a:None)

def test_unknown_feature(flags):
    with pytest.raises(ValueError):run(flags,names=['bad'])

def test_duplicate_subject(flags):
    with pytest.raises(ValueError):run(flags,subjects=['alice','alice'])

def test_invalid_mode(flags):
    with pytest.raises(ValueError):run(flags,include_reasons=1)
