import pytest
from itertools import repeat
from pyweb.queue_handler_middleware_pipeline import JobPipeline as P
def twice(value,next_handler):return next_handler(value)+next_handler(value)

def test_contract_1():
    assert P(lambda x:x+1)(1)==2

def test_contract_2():
    assert P(lambda x:x*2,[lambda x,n:n(x+1)])(2)==6

def test_contract_3():
    assert P(lambda x:x,[twice])(2)==4

def test_contract_4():
    with pytest.raises(RuntimeError):P(lambda x:x,[twice],single_use=True)(2)

def test_contract_5():
    seen=[];p=P(seen.append,[lambda x,n:'skip'],single_use=True);assert p(1)=='skip' and seen==[]

def test_contract_6():
    p=P(lambda x:x,[lambda x,n:n(x)],single_use=True);assert p(1)==1 and p(2)==2

def test_contract_7():
    saved=[];P(lambda x:x,[lambda x,n:saved.append(n)],single_use=True)(1)
    with pytest.raises(RuntimeError):saved[0](1)

def test_contract_8():
    with pytest.raises(ValueError):P(lambda x:x,repeat(twice))

def test_contract_9():
    with pytest.raises(ValueError):P(None)

def test_contract_10():
    with pytest.raises(ValueError):P(lambda x:x,single_use=1)
