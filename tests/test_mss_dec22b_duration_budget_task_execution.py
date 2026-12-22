from pyweb import scheduler_duration_budget as m
from datetime import timedelta
import pytest
d=timedelta(seconds=1);b=m.DurationBudget(5*d)

def test_duration_task_plan():
    assert m.duration_task_plan(b,{'a':2*d,'b':4*d})['deferred']==('b',)

def test_duration_task_require():
    assert m.duration_task_require(b,{'a':d})['admitted']==('a',)

def test_duration_clock_value():
    assert m.duration_clock_value(lambda:1)==1

def test_duration_execute_tasks():
    assert m.duration_execute_tasks(b,{'a':d},{'a':lambda:1},clock=lambda:0)['results']=={'a':1}

def test_duration_execution_require_complete():
    assert m.duration_execution_require_complete({'results':{'a':1},'deferred':(),'overrun':timedelta(0)})=={'a':1}

def test_duration_named_allocations():
    assert sum((v.maximum for v in m.duration_named_allocations(b,{'a':1,'b':1}).values()),timedelta(0))==5*d

def test_duration_budget_inventory():
    assert m.duration_budget_inventory({'a':b})=={'a':b}

def test_duration_budget_documents():
    assert m.duration_budget_documents({'a':b})=={'a':{'maximum_us':5000000}}

def test_duration_budget_restore():
    assert m.duration_budget_restore(m.duration_budget_documents({'a':b}))=={'a':b}

def test_duration_budget_fleet_report():
    assert m.duration_budget_fleet_report({'a':b},{'a':d})['a']['remaining']==4*d
