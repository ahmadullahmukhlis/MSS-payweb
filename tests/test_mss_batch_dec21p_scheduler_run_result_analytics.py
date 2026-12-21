from pyweb import scheduler_run_result as m
from datetime import datetime,timedelta,timezone
import pytest

t=datetime(2026,1,1,tzinfo=timezone.utc)
rows=(m.RunResult(t,t+timedelta(seconds=2),'success'),m.RunResult(t+timedelta(seconds=1),t+timedelta(seconds=6),'failure'))

def test_run_result_inventory():
    assert m.run_result_inventory(rows)==rows

def test_run_outcome_counts():
    assert m.run_outcome_counts(rows)=={'success':1,'failure':1,'cancelled':0}

def test_run_total_seconds():
    assert m.run_total_seconds(rows)==7

def test_run_average_seconds():
    assert m.run_average_seconds(rows)==3.5

def test_run_select_outcome():
    assert m.run_select_outcome(rows,'failure')==(rows[1],)

def test_run_longest():
    assert m.run_longest(rows)==rows[1]

def test_run_over_budget():
    assert m.run_over_budget(rows,3)==(rows[1],)

def test_run_overlap_pairs():
    assert m.run_overlap_pairs(rows)==((0,1),)

def test_run_success_ratio():
    assert m.run_success_ratio(rows)==0.5

def test_run_summary():
    assert m.run_summary(rows)=={'total':2,'outcomes':{'success':1,'failure':1,'cancelled':0},'total_seconds':7,'average_seconds':3.5,'success_ratio':0.5}

def test_invalid_results():
    with pytest.raises(ValueError): m.run_result_inventory(rows,maximum=1)
    with pytest.raises(ValueError): m.run_over_budget(rows,-1)
    assert m.run_success_ratio([]) is None
