import pytest
from pyweb import telescope_retention as m

def test_retention_cutoff():
    assert m.retention_cutoff(1,100000)==13600

def test_retention_models():
    assert set(m.retention_models())=={'requests','watchers'}

def test_retention_policy():
    with pytest.raises(ValueError):m.retention_policy({'other':3})

def test_retention_plan():
    assert m.retention_plan({'requests':1},now=86400)['requests']['cutoff']==0

def test_retention_candidates():
    assert callable(m.retention_candidates)

def test_retention_preview():
    with pytest.raises(ValueError):m.retention_preview(None,{},now=0)

def test_retention_apply():
    with pytest.raises(ValueError):m.retention_apply(None,{'requests':0})

def test_retention_run():
    with pytest.raises(ValueError):m.retention_run(None,{'requests':1},max_batches=0)

def test_retention_total():
    assert m.retention_total({'deleted':{'requests':3,'watchers':4}})==7

def test_retention_require_complete():
    with pytest.raises(RuntimeError):m.retention_require_complete({'more':True})
