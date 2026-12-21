from pyweb import scheduler_execution_history as m
from unittest.mock import patch
import pytest
rows=({'id':'a','state':'completed','started':1,'finished':3},{'id':'b','state':'failed','started':4,'finished':9},{'id':'c','state':'running','started':10,'finished':None})
def run(fn,*args,**kwargs):
    with patch.object(m,'history_window',return_value=rows): return fn(None,'task',*args,**kwargs)

def test_history_window_count():
    assert run(m.history_window_count)==3

def test_history_window_completed_ids():
    assert run(m.history_window_completed_ids)==('a',)

def test_history_window_terminal_count():
    assert run(m.history_window_terminal_count)==2

def test_history_window_first():
    assert run(m.history_window_first)['id']=='a'

def test_history_window_median():
    assert run(m.history_window_median)==3.5

def test_history_window_total_duration():
    assert run(m.history_window_total_duration)==7

def test_history_window_failure_ratio():
    assert run(m.history_window_failure_ratio)==0.5

def test_history_window_require_terminal():
    assert _terminal()

def test_history_window_duration_budget():
    assert run(m.history_window_duration_budget,maximum_seconds=5)==(2,5)

def test_history_window_outcome_report():
    assert run(m.history_window_outcome_report)=={'total':3,'terminal':2,'running':1,'failed':1}

def _terminal():
    with pytest.raises(RuntimeError): run(m.history_window_require_terminal)
    return True
