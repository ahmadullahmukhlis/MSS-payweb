import pytest
from pyweb import queue_fair_dispatch_plan as m

def test_dispatch_costs():
    with pytest.raises(ValueError):m.dispatch_costs({'a':1},{'a':0})

def test_dispatch_limits():
    assert m.dispatch_limits({'a':4},{'a':2})=={'a':2}

def test_dispatch_cursor_order():
    assert m.dispatch_cursor_order({'a':1,'b':2},'a')==('b','a')

def test_cost_dispatch():
    assert m.cost_dispatch({'a':2,'b':2},{'a':2,'b':1},budget=3)['plan']==('a','b')

def test_dispatch_plan_cost():
    assert m.dispatch_plan_cost(['a','b','a'],{'a':2,'b':1})==5

def test_dispatch_require_budget():
    with pytest.raises(ValueError):m.dispatch_require_budget(['a'],{'a':2},1)

def test_dispatch_cost_batches():
    assert m.dispatch_cost_batches(['a','a','b'],{'a':2,'b':1},batch_budget=3)==(('a',),('a','b'))

def test_cost_dispatch_report():
    assert m.cost_dispatch_report({'a':3},{'a':2},budget=3)['remaining']=={'a':2}

def test_dispatch_resume():
    a=m.cost_dispatch({'a':2,'b':2},{'a':1,'b':1},budget=1);assert m.dispatch_resume({'a':2,'b':2},{'a':1,'b':1},a,budget=1)['plan']==('b',)

def test_dispatch_affordable_backlogs():
    assert m.dispatch_affordable_backlogs({'a':5},{'a':3},7)=={'a':2}
