import pytest
from pyweb import pennant_conditional as m
from pyweb.pennant import Features,Feature
@pytest.fixture
def features():return Features(None,{'alpha':Feature(),'beta':Feature()})
def row(name='alpha',subject='user',expected=False,enabled=True):return dict(name=name,subject=subject,expected=expected,enabled=enabled)

def test_conditional_change(features):
    assert m.conditional_change(features,**row())==row()

def test_conditional_plan(features):
    with pytest.raises(ValueError):m.conditional_plan(features,[row(),row()])

def test_conditional_plan_summary(features):
    assert m.conditional_plan_summary(features,[row(),row('beta',enabled=None)])['deletions']==1

def test_conditional_plan_digest(features):
    assert m.conditional_plan_digest(features,[row(),row('beta')])==m.conditional_plan_digest(features,[row('beta'),row()])

def test_authorize_conditional_plan(features):
    with pytest.raises(PermissionError):m.authorize_conditional_plan(features,1,[row()],lambda *a:False)

def test_conditional_statement(features):
    assert m.conditional_statement(features,row()).is_update

def test_conditional_plan_statements(features):
    assert len(m.conditional_plan_statements(features,1,[row()],lambda *a:True))==1

def test_compare_assignment_batch(features):
    with pytest.raises(PermissionError):m.compare_assignment_batch(features,1,[row()],authorize=lambda *a:False)

def test_compare_confirmed_batch(features):
    with pytest.raises(ValueError):m.compare_confirmed_batch(features,1,[row()],authorize=lambda *a:True,expected_digest='bad')

def test_require_assignment_batch(features):
    with pytest.raises(PermissionError):m.require_assignment_batch(features,None,[row()],authorize=lambda *a:True)
