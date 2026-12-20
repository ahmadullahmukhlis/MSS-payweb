from pyweb.contract_queue_batch_progress import *

def test_contract_1():
    assert batch_finished(10,3,2,1)==6

def test_contract_2():
    assert batch_remaining(10,3,2)==5

def test_contract_3():
    assert batch_progress(10,3,2)==.5

def test_contract_4():
    assert batch_succeeded(3,3,0)

def test_contract_5():
    assert batch_status(3,2,1)=='failed'
