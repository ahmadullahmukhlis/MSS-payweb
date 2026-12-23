import pytest
from pyweb import telescope_query_budget as m

def test_validate_route_budgets():
    with pytest.raises(ValueError): m.validate_route_budgets({'/':-1})

def test_authorize_budget_routes():
    with pytest.raises(PermissionError): m.authorize_budget_routes('u',{'/x':1},lambda a,r:False)

def test_query_budget_batch():
    assert m.query_budget_batch(None,'u',{},lambda a,r:True)=={}

def test_budget_violation_rate():
    assert m.budget_violation_rate({'requests':10,'over_budget':2})==.2

def test_budget_health():
    assert m.budget_health({'requests':0,'over_budget':0}) is None

def test_budget_rank():
    assert m.budget_rank({'b':{'over_budget':1,'queries':2},'a':{'over_budget':2,'queries':1}})==('a','b')

def test_budget_totals():
    assert m.budget_totals({'a':{'requests':2,'queries':8,'over_budget':1}})['average']==4

def test_budget_regression():
    a={'requests':10,'over_budget':1,'average':2};b={'requests':10,'over_budget':2,'average':4};assert m.budget_regression(a,b)['average_delta']==2

def test_budget_require_healthy():
    with pytest.raises(RuntimeError): m.budget_require_healthy({'/':{'requests':10,'over_budget':2}})

def test_query_budget_audit():
    assert m.query_budget_audit(None,'u',{},lambda a,r:True)['totals']['requests']==0
