from pyweb.contract_queue_state_report import *
import hashlib

def test_contract_1():
    assert state_counts(['pending','pending'])['pending']==2

def test_contract_2():
    assert pending_work(['running','pending','failed'])==2

def test_contract_3():
    assert failure_ratio(['failed','completed'])==.5

def test_contract_4():
    assert is_drained(['completed','failed'])

def test_contract_5():
    assert terminal_count(['pending','failed','completed'])==2
