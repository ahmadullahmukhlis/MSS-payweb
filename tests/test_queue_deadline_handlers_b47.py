import pytest
from pyweb.queue_deadline_handlers import Deadline,DeadlineHandler
def test_contract_1():
    assert Deadline(10).expired(10)

def test_contract_2():
    assert not Deadline(10).expired(9)

def test_contract_3():
    assert DeadlineHandler(lambda x:x,clock=lambda:9)({'expires_at':10,'data':3})==3

def test_contract_4():
    assert DeadlineHandler(lambda x:pytest.fail('called'),clock=lambda:10)({'expires_at':10,'data':3})=={'skipped':'expired'}

def test_contract_5():
    calls=[];h=DeadlineHandler(lambda x:None,clock=lambda:10,on_expired=calls.append);h({'expires_at':10,'data':3});assert calls==[3]

def test_contract_6():
    with pytest.raises(ValueError):Deadline(float('nan'))

def test_contract_7():
    with pytest.raises(ValueError):Deadline(True)

def test_contract_8():
    with pytest.raises(ValueError):Deadline(10).expired(float('inf'))

def test_contract_9():
    with pytest.raises(ValueError):DeadlineHandler(lambda x:x)({'expires_at':10})

def test_contract_10():
    with pytest.raises(TypeError):DeadlineHandler(None)
