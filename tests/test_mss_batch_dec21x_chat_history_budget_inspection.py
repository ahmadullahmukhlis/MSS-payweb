from pyweb import ai_chat_turn_history_window as m
import pytest
rows=[{'role':'system','content':'S'},{'role':'user','content':'Q'},{'role':'assistant','content':'A'},{'role':'user','content':'Next'}]

def test_history_role_counts():
    assert m.history_role_counts(rows)=={'system':1,'user':2,'assistant':1}

def test_history_turn_sizes():
    assert m.history_turn_sizes(rows)==(2,4)

def test_history_system_bytes():
    assert m.history_system_bytes(rows)==1

def test_history_complete_turns():
    assert len(m.history_complete_turns(rows))==1

def test_history_pending_message():
    assert m.history_pending_message(rows)['content']=='Next'

def test_history_total_bytes():
    assert m.history_total_bytes(rows)==7

def test_history_require_complete():
    assert m.history_require_complete(rows[:-1])==rows[:-1]

def test_history_drop_pending():
    assert m.history_drop_pending(rows)==rows[:-1]

def test_history_budget_capacity():
    assert m.history_budget_capacity(rows,max_bytes=10,max_messages=5)=={'bytes':3,'messages':1}

def test_history_require_no_truncation():
    assert m.history_require_no_truncation(rows)==rows

