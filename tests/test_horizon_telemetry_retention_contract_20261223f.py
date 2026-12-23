import pytest
from unittest.mock import MagicMock
from pyweb import horizon_history_retention as m
def row(i=1,minute=10):return {'id':i,'minute':minute,'worker':'a'*32,'outcome':'done'}

def test_retention_cutoff():
    assert m.retention_cutoff(1,86400)==0

def test_retention_scope():
    assert m.retention_scope(['a'*32],['done'])[1]==('done',)

def test_retention_preview():
    with pytest.raises(PermissionError):m.retention_preview(None,1,lambda *a:False,workers=['a'*32])

def test_validate_retention_plan():
    assert m.validate_retention_plan({'cutoff':20,'items':[row()],'more':False})['items']==(row(),)

def test_retention_digest():
    assert len(m.retention_digest({'cutoff':20,'items':[row()],'more':False}))==64

def test_retention_plan_report():
    assert m.retention_plan_report({'cutoff':20,'items':[row()],'more':False})['eligible']==1

def test_retention_exclude():
    assert m.retention_exclude({'cutoff':20,'items':[row()],'more':False},[1])['items']==()

def test_retention_apply():
    p={'cutoff':20,'items':[row()],'more':False}
    with pytest.raises(ValueError):m.retention_apply(None,1,lambda *a:True,p,expected='bad')

def test_prune_authorized_attempts():
    with pytest.raises(PermissionError):m.prune_authorized_attempts(None,1,lambda *a:False,workers=['a'*32])

def test_retention_require_complete():
    with pytest.raises(RuntimeError):m.retention_require_complete({'removed':1,'more':True})
