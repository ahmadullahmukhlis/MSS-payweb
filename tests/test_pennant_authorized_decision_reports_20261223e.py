import pytest
from pyweb import pennant_explain as m
@pytest.fixture
def rows():return [{'feature':'beta','active':True,'reason':'rollout'},{'feature':'reports','active':False,'reason':'override'}]

def test_validate_feature_explanations(rows):
    assert m.validate_feature_explanations(rows)['beta']['active']

def test_explanation_reason_counts(rows):
    assert m.explanation_reason_counts(rows)=={'rollout':1,'override':1}

def test_explanation_active(rows):
    assert m.explanation_active(rows)==('beta',)

def test_explanation_overridden(rows):
    assert m.explanation_overridden(rows)==('reports',)

def test_explanation_changes(rows):
    assert m.explanation_changes(rows,rows)=={}

def test_require_explanation_states(rows):
    with pytest.raises(RuntimeError):m.require_explanation_states(rows,{'beta':False})

def test_explain_feature_batch(rows):
    with pytest.raises(TypeError):m.explain_feature_batch(None,None,[],'x',None,None)

def test_explanation_report(rows):
    assert m.explanation_report(rows)['count']==2

def test_inspect_feature_decisions(rows):
    with pytest.raises(TypeError):m.inspect_feature_decisions(None,None,[],'x',None,None)

def test_explanation_flag_snapshot(rows):
    assert m.explanation_flag_snapshot(rows)=={'beta':True,'reports':False}
