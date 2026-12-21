from pyweb import queue_history as m
import pytest
rows={'points':[{'minute':60,'done':2,'failed':1,'retried':1,'average_runtime_ms':10.0},{'minute':120,'done':1,'failed':0,'retried':0,'average_runtime_ms':5.0}],'attempts':5,'workers':[{'id':'a','attempts':4,'last_recorded_minute':120}]}

def test_history_outcome_totals():
    assert m.history_outcome_totals(rows)=={'done':3,'failed':1,'retried':1}

def test_history_terminal_count():
    assert m.history_terminal_count(rows)==4

def test_history_terminal_success():
    assert m.history_terminal_success(rows)==0.75

def test_history_retry_ratio():
    assert m.history_retry_ratio(rows).numerator==1

def test_history_peak_attempts():
    assert m.history_peak_attempts(rows)['minute']==60

def test_history_active_minutes():
    assert m.history_active_minutes(rows)==(60,120)

def test_history_failed_minutes():
    assert m.history_failed_minutes(rows)==(60,)

def test_history_worker_coverage():
    assert m.history_worker_coverage(rows)=={'attempts':5,'reported_worker_attempts':4}

def test_history_require_consistency():
    assert m.history_require_consistency(rows)['done']==3

def test_history_health_summary():
    assert m.history_health_summary(rows)['terminal_success']==0.75
