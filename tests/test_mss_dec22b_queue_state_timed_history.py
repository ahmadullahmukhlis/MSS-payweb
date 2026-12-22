from pyweb import queue_job_state_transitions as m
import pytest
rows=[{'state':'pending','at':1},{'state':'running','at':3},{'state':'succeeded','at':5}]

def test_timed_state_history():
    assert m.timed_state_history(rows)==tuple(rows)

def test_timed_state_append():
    assert m.timed_state_append(rows[:2],'succeeded',5)==tuple(rows)

def test_timed_state_durations():
    assert m.timed_state_durations(rows,6)=={'pending':2,'running':2,'succeeded':1}

def test_timed_state_attempts():
    assert m.timed_state_attempts(rows)==1

def test_timed_state_require_attempts():
    assert m.timed_state_require_attempts(rows,1)==1

def test_timed_state_report():
    assert m.timed_state_report(rows,6)['terminal']

def test_timed_state_require_duration():
    assert m.timed_state_require_duration(rows,6,{'running':2})['running']==2

def test_timed_state_extension():
    assert m.timed_state_extension(rows[:2],rows)==(rows[-1],)

def test_timed_state_digest():
    assert len(m.timed_state_digest(rows))==64

def test_timed_state_verify():
    assert m.timed_state_verify(rows,m.timed_state_digest(rows))==tuple(rows)

