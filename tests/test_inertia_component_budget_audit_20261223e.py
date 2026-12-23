import pytest
from starlette.responses import Response
from pyweb import inertia_page_response_size_budget as m
@pytest.fixture
def response():return Response(b'x'*1200)

def test_response_budget_ratio(response):
    assert m.response_budget_ratio(response,2400)==.5

def test_budget_overage(response):
    assert m.budget_overage(response,1024)==176

def test_response_budget_batch(response):
    assert not m.response_budget_batch({'home':response},default=1024)['home']['fits']

def test_require_response_budgets(response):
    with pytest.raises(ValueError):m.require_response_budgets({'home':response},default=1024)

def test_budget_policy_changes(response):
    assert m.budget_policy_changes({'home':1024},{'home':2048})['changed']==('home',)

def test_budget_policy_tighten(response):
    assert m.budget_policy_tighten({'home':4096},2048)=={'home':2048}

def test_response_size_changes(response):
    assert m.response_size_changes({'a':response},{'a':Response(b'x')})['a']==-1199

def test_require_response_growth(response):
    with pytest.raises(ValueError):m.require_response_growth({'a':Response(b'x')},{'a':response})

def test_budget_response_summary(response):
    assert m.budget_response_summary({'home':response},default=1024)['over_budget']==('home',)

def test_budget_near_limit(response):
    assert m.budget_near_limit({'home':response},default=1200)==('home',)
